//! The screen pipette (0.5.18, #114): the colour of any pixel on the screen, also over other programs.
//!
//! The embedded browser's own eyedropper does nothing inside the app's window, so Windows is asked directly: while
//! picking, low-level mouse and keyboard hooks catch the click (and Esc, or a right-click, to give up) before any
//! window sees it, the mouse shows a cross, and the pixels around the mouse are read from the screen for a
//! magnified preview.
//!
//! 0.6.3 (#114, a tester on Windows 10): the hooks have a thread of their own that only waits for messages, so
//! Windows never waits for them (before, they shared a thread with the slow screen reading: the mouse lagged, and
//! Windows dropped a hook that answered late, so Esc reached the window and a click could reach it half-way, leaving
//! the window holding the mouse). A button's release is swallowed exactly when its press was, and the pipette ends
//! only once the buttons it swallowed are up (a right-click no longer opens the menu on its release). The square
//! around the mouse is copied from the screen in one go, not pixel by pixel.

use std::sync::atomic::{AtomicBool, AtomicI32, AtomicU32, AtomicU8, Ordering};
use std::time::{Duration, Instant};

use windows::Win32::Foundation::{LPARAM, LRESULT, POINT, WPARAM};
use windows::Win32::Graphics::Gdi::{
    BitBlt, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject, GetDC, GetDIBits, ReleaseDC, SelectObject, BITMAPINFO,
    BITMAPINFOHEADER, BI_RGB, CAPTUREBLT, DIB_RGB_COLORS, SRCCOPY,
};
use windows::Win32::System::Threading::GetCurrentThreadId;
use windows::Win32::UI::Input::KeyboardAndMouse::GetAsyncKeyState;
use windows::Win32::UI::WindowsAndMessaging::{
    CallNextHookEx, CopyIcon, GetCursorPos, GetMessageW, LoadCursorW, PostThreadMessageW, SetSystemCursor, SetWindowsHookExW, SystemParametersInfoW,
    UnhookWindowsHookEx, HCURSOR, HICON, IDC_CROSS, KBDLLHOOKSTRUCT, MSG, OCR_NORMAL, SPI_SETCURSORS, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS, WH_KEYBOARD_LL,
    WH_MOUSE_LL, WM_KEYDOWN, WM_KEYUP, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_QUIT, WM_RBUTTONDOWN, WM_RBUTTONUP, WM_SYSKEYDOWN, WM_SYSKEYUP,
};

/// 0 picking, 2 taken (the left button released), 3 given up (Esc, a right-click, the time limit).
static STATE: AtomicU8 = AtomicU8::new(0);
/// The left or right button's press was swallowed, so its release must be swallowed too (and the pipette waits for it).
static HELD_L: AtomicBool = AtomicBool::new(false);
static HELD_R: AtomicBool = AtomicBool::new(false);
/// Where the left button was released (the pixel taken).
static AT_X: AtomicI32 = AtomicI32::new(0);
static AT_Y: AtomicI32 = AtomicI32::new(0);
/// The hooks' thread, to tell it to stop.
static HOOK_THREAD: AtomicU32 = AtomicU32::new(0);
const VK_ESCAPE: u32 = 0x1B;
/// The preview's side in pixels (odd: the mouse's pixel in the middle).
pub const SIDE: i32 = 11;

/// What the mouse hook does with one message: swallow it, and the new state. Kept apart from Windows so it can be tested.
fn on_mouse(msg: u32, state: u8, held_l: &mut bool, held_r: &mut bool) -> (bool, u8) {
    match msg {
        WM_LBUTTONDOWN if state == 0 => {
            *held_l = true;
            (true, 0)
        }
        WM_LBUTTONUP if *held_l => {
            *held_l = false;
            (true, if state == 0 { 2 } else { state })
        }
        WM_RBUTTONDOWN if state == 0 => {
            *held_r = true;
            (true, 3)
        }
        WM_RBUTTONUP if *held_r => {
            *held_r = false;
            (true, state)
        }
        // a press made before the pipette started, or after it ended, goes to its window as usual, and so does its release
        _ => (false, state),
    }
}

/// The pipette has ended (taken or given up) and holds no button.
fn finished() -> bool {
    STATE.load(Ordering::SeqCst) != 0 && !HELD_L.load(Ordering::SeqCst) && !HELD_R.load(Ordering::SeqCst)
}

unsafe extern "system" fn mouse(code: i32, w: WPARAM, l: LPARAM) -> LRESULT {
    if code >= 0 {
        let (mut hl, mut hr) = (HELD_L.load(Ordering::SeqCst), HELD_R.load(Ordering::SeqCst));
        let msg = w.0 as u32;
        let (swallow, state) = on_mouse(msg, STATE.load(Ordering::SeqCst), &mut hl, &mut hr);
        if msg == WM_LBUTTONUP && swallow {
            let p = unsafe { &*(l.0 as *const windows::Win32::UI::WindowsAndMessaging::MSLLHOOKSTRUCT) }.pt;
            AT_X.store(p.x, Ordering::SeqCst);
            AT_Y.store(p.y, Ordering::SeqCst);
        }
        HELD_L.store(hl, Ordering::SeqCst);
        HELD_R.store(hr, Ordering::SeqCst);
        STATE.store(state, Ordering::SeqCst);
        if swallow {
            return LRESULT(1); // no window under the mouse is clicked
        }
    }
    unsafe { CallNextHookEx(None, code, w, l) }
}

unsafe extern "system" fn keys(code: i32, w: WPARAM, l: LPARAM) -> LRESULT {
    if code >= 0 {
        let k = unsafe { &*(l.0 as *const KBDLLHOOKSTRUCT) };
        if k.vkCode == VK_ESCAPE {
            match w.0 as u32 {
                WM_KEYDOWN | WM_SYSKEYDOWN => {
                    let _ = STATE.compare_exchange(0, 3, Ordering::SeqCst, Ordering::SeqCst);
                    return LRESULT(1); // the window never sees this Esc (it would close the dialog)
                }
                WM_KEYUP | WM_SYSKEYUP => return LRESULT(1),
                _ => {}
            }
        }
    }
    unsafe { CallNextHookEx(None, code, w, l) }
}

/// The hooks' thread: installs both hooks and only waits for messages (Windows calls the hooks through them), so a
/// hook always answers at once. Sends whether the hooks are in place, then runs until told to stop.
fn hook_thread(ready: std::sync::mpsc::Sender<Result<(), String>>) {
    unsafe {
        HOOK_THREAD.store(GetCurrentThreadId(), Ordering::SeqCst);
        let m = match SetWindowsHookExW(WH_MOUSE_LL, Some(mouse), None, 0) {
            Ok(m) => m,
            Err(e) => {
                let _ = ready.send(Err(format!("The pipette cannot watch the mouse: {e}")));
                return;
            }
        };
        let k = match SetWindowsHookExW(WH_KEYBOARD_LL, Some(keys), None, 0) {
            Ok(k) => k,
            Err(e) => {
                let _ = UnhookWindowsHookEx(m);
                let _ = ready.send(Err(format!("The pipette cannot watch the keyboard: {e}")));
                return;
            }
        };
        let _ = ready.send(Ok(()));
        let mut msg = MSG::default();
        // GetMessage returns 0 on WM_QUIT (sent by pick_colour when it ends) and -1 on an error
        while GetMessageW(&mut msg, None, 0, 0).0 > 0 {}
        let _ = UnhookWindowsHookEx(m);
        let _ = UnhookWindowsHookEx(k);
    }
}

/// Puts the cross cursor back to the system's own cursors whatever happens (also on an early return or a panic).
struct Restore;
impl Drop for Restore {
    fn drop(&mut self) {
        unsafe {
            let _ = SystemParametersInfoW(SPI_SETCURSORS, 0, None, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS(0));
        }
    }
}

/// `0xRRGGBB` from a DIB pixel (`0xAARRGGBB` little-endian: blue, green, red, unused).
fn rgb(bgra: u32) -> u32 {
    bgra & 0x00FF_FFFF
}

/// Picks a colour on the screen. `seen` gets, whenever the mouse moves, the colour under it and the `SIDE` × `SIDE`
/// pixels around it (rows from the top, `0xRRGGBB`). Returns the colour taken, or `None` when given up (Esc, a
/// right-click, or a minute without a click).
pub fn pick_colour(mut seen: impl FnMut(u32, Vec<u32>)) -> Result<Option<u32>, String> {
    STATE.store(0, Ordering::SeqCst);
    HELD_L.store(false, Ordering::SeqCst);
    HELD_R.store(false, Ordering::SeqCst);
    let (tx, rx) = std::sync::mpsc::channel();
    let hooks = std::thread::spawn(move || hook_thread(tx));
    match rx.recv() {
        Ok(Ok(())) => {}
        Ok(Err(e)) => {
            let _ = hooks.join();
            return Err(e);
        }
        Err(_) => return Err("The pipette could not start.".into()),
    }
    let restore = Restore;
    unsafe {
        if let Ok(c) = LoadCursorW(None, IDC_CROSS).and_then(|c| CopyIcon(HICON(c.0))) {
            let _ = SetSystemCursor(HCURSOR(c.0), OCR_NORMAL);
        }
    }
    let start = Instant::now();
    let mut last = POINT { x: i32::MIN, y: i32::MIN };
    while !finished() {
        if start.elapsed() > Duration::from_secs(60) {
            let _ = STATE.compare_exchange(0, 3, Ordering::SeqCst, Ordering::SeqCst);
        }
        // 0.6.8 (#114): Esc is also read from the keyboard itself, for when the keyboard hook is not called
        if (unsafe { GetAsyncKeyState(VK_ESCAPE as i32) } as u16) & 0x8000 != 0 {
            cancel();
        }
        let mut p = POINT::default();
        if STATE.load(Ordering::SeqCst) == 0 && unsafe { GetCursorPos(&mut p) }.is_ok() && (p.x != last.x || p.y != last.y) {
            last = p;
            if let Some(grid) = unsafe { square(p) } {
                seen(grid[(SIDE / 2 * SIDE + SIDE / 2) as usize], grid);
            }
        }
        std::thread::sleep(Duration::from_millis(25));
    }
    unsafe {
        let _ = PostThreadMessageW(HOOK_THREAD.load(Ordering::SeqCst), WM_QUIT, WPARAM(0), LPARAM(0));
    }
    let _ = hooks.join();
    drop(restore);
    if STATE.load(Ordering::SeqCst) != 2 {
        return Ok(None);
    }
    let at = POINT { x: AT_X.load(Ordering::SeqCst), y: AT_Y.load(Ordering::SeqCst) };
    Ok(unsafe { square(at) }.map(|g| g[(SIDE / 2 * SIDE + SIDE / 2) as usize]))
}

/// Gives the pipette up (0.6.8, #114: the window saw Esc while picking).
pub fn cancel() {
    let _ = STATE.compare_exchange(0, 3, Ordering::SeqCst, Ordering::SeqCst);
}

/// The `SIDE` × `SIDE` pixels around `p` (rows from the top), copied from the screen in one go.
unsafe fn square(p: POINT) -> Option<Vec<u32>> {
    unsafe {
        let screen = GetDC(None);
        let mem = CreateCompatibleDC(Some(screen));
        let bmp = CreateCompatibleBitmap(screen, SIDE, SIDE);
        let old = SelectObject(mem, bmp.into());
        let h = SIDE / 2;
        let ok = BitBlt(mem, 0, 0, SIDE, SIDE, Some(screen), p.x - h, p.y - h, SRCCOPY | CAPTUREBLT).is_ok();
        let mut info = BITMAPINFO {
            bmiHeader: BITMAPINFOHEADER {
                biSize: std::mem::size_of::<BITMAPINFOHEADER>() as u32,
                biWidth: SIDE,
                biHeight: -SIDE, // rows from the top
                biPlanes: 1,
                biBitCount: 32,
                biCompression: BI_RGB.0,
                ..Default::default()
            },
            ..Default::default()
        };
        let mut px = vec![0u32; (SIDE * SIDE) as usize];
        SelectObject(mem, old);
        let rows = if ok { GetDIBits(mem, bmp, 0, SIDE as u32, Some(px.as_mut_ptr().cast()), &mut info, DIB_RGB_COLORS) } else { 0 };
        let _ = DeleteObject(bmp.into());
        let _ = DeleteDC(mem);
        ReleaseDC(None, screen);
        (rows == SIDE).then(|| px.into_iter().map(rgb).collect())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dib_pixels_become_rgb() {
        assert_eq!(rgb(0xFF_11_22_33), 0x11_22_33);
        assert_eq!(rgb(0x00_00_00_FF), 0x00_00_FF);
    }

    /// #114: a click is taken on its release, and both halves are swallowed; a right-click gives up and its release is
    /// swallowed too (no menu); a press from before the pipette, or after it ended, is left to its window with its release.
    #[test]
    fn buttons_are_swallowed_in_pairs() {
        let (mut l, mut r) = (false, false);
        assert_eq!(on_mouse(WM_LBUTTONDOWN, 0, &mut l, &mut r), (true, 0));
        assert!(l);
        assert_eq!(on_mouse(WM_LBUTTONUP, 0, &mut l, &mut r), (true, 2));
        assert!(!l);
        let (mut l, mut r) = (false, false);
        assert_eq!(on_mouse(WM_RBUTTONDOWN, 0, &mut l, &mut r), (true, 3));
        assert!(r);
        // given up, but the right button's release is still swallowed, so the window opens no menu
        assert_eq!(on_mouse(WM_RBUTTONUP, 3, &mut l, &mut r), (true, 3));
        assert!(!r);
        // a release whose press the pipette never saw goes to the window (it holds the mouse until it gets it)
        let (mut l, mut r) = (false, false);
        assert_eq!(on_mouse(WM_LBUTTONUP, 0, &mut l, &mut r), (false, 0));
        assert_eq!(on_mouse(WM_RBUTTONUP, 0, &mut l, &mut r), (false, 0));
        // after the end, presses are the window's again
        assert_eq!(on_mouse(WM_LBUTTONDOWN, 3, &mut l, &mut r), (false, 3));
        assert!(!l);
        // a left click while the right button is held (given up) only finishes the right button's pair
        let (mut l, mut r) = (false, true);
        assert_eq!(on_mouse(WM_LBUTTONDOWN, 3, &mut l, &mut r), (false, 3));
    }
}
