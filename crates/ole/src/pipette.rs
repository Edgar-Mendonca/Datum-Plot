//! The screen pipette (0.5.18, #114): the colour of any pixel on the screen, also over other programs.
//!
//! The embedded browser's own eyedropper does nothing inside the app's window, so Windows is asked directly: while
//! picking, low-level mouse and keyboard hooks catch the click (and Esc, or a right-click, to give up) before any
//! window sees it, the mouse shows a cross, and the pixels around the mouse are read from the screen for a
//! magnified preview. Everything runs on the calling thread, which pumps its messages so the hooks are called.

use std::sync::atomic::{AtomicU8, Ordering};
use std::time::{Duration, Instant};

use windows::Win32::Foundation::{LPARAM, LRESULT, POINT, WPARAM};
use windows::Win32::Graphics::Gdi::{GetDC, GetPixel, ReleaseDC};
use windows::Win32::UI::WindowsAndMessaging::{
    CallNextHookEx, CopyIcon, DispatchMessageW, GetCursorPos, LoadCursorW, PeekMessageW, SetSystemCursor, SetWindowsHookExW, SystemParametersInfoW,
    TranslateMessage, UnhookWindowsHookEx, HICON, IDC_CROSS, KBDLLHOOKSTRUCT, MSG, OCR_NORMAL, PM_REMOVE, SPI_SETCURSORS, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS,
    WH_KEYBOARD_LL, WH_MOUSE_LL, WM_KEYDOWN, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP, WM_SYSKEYDOWN,
};

/// 0 picking, 1 left button down (taken on release), 2 taken, 3 given up.
static STATE: AtomicU8 = AtomicU8::new(0);
const VK_ESCAPE: u32 = 0x1B;
/// The preview's side in pixels (odd: the mouse's pixel in the middle).
pub const SIDE: i32 = 11;

unsafe extern "system" fn mouse(code: i32, w: WPARAM, l: LPARAM) -> LRESULT {
    if code >= 0 {
        match w.0 as u32 {
            WM_LBUTTONDOWN => {
                STATE.store(1, Ordering::SeqCst);
                return LRESULT(1); // swallowed: no window under the mouse is clicked
            }
            WM_LBUTTONUP => {
                if STATE.load(Ordering::SeqCst) == 1 {
                    STATE.store(2, Ordering::SeqCst);
                }
                return LRESULT(1);
            }
            WM_RBUTTONDOWN | WM_RBUTTONUP => {
                STATE.store(3, Ordering::SeqCst);
                return LRESULT(1);
            }
            _ => {}
        }
    }
    unsafe { CallNextHookEx(None, code, w, l) }
}

unsafe extern "system" fn keys(code: i32, w: WPARAM, l: LPARAM) -> LRESULT {
    if code >= 0 && matches!(w.0 as u32, WM_KEYDOWN | WM_SYSKEYDOWN) {
        let k = unsafe { &*(l.0 as *const KBDLLHOOKSTRUCT) };
        if k.vkCode == VK_ESCAPE {
            STATE.store(3, Ordering::SeqCst);
            return LRESULT(1);
        }
    }
    unsafe { CallNextHookEx(None, code, w, l) }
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

/// `0xRRGGBB` from a GDI colour (`0x00BBGGRR`).
fn rgb(c: u32) -> u32 {
    ((c & 0xFF) << 16) | (c & 0xFF00) | ((c >> 16) & 0xFF)
}

/// Picks a colour on the screen. `seen` gets, whenever the mouse moves, the colour under it and the `SIDE` × `SIDE`
/// pixels around it (rows from the top, `0xRRGGBB`). Returns the colour taken, or `None` when given up (Esc, a
/// right-click, or a minute without a click).
pub fn pick_colour(mut seen: impl FnMut(u32, Vec<u32>)) -> Result<Option<u32>, String> {
    STATE.store(0, Ordering::SeqCst);
    let (m, k) = unsafe {
        let m = SetWindowsHookExW(WH_MOUSE_LL, Some(mouse), None, 0).map_err(|e| format!("The pipette cannot watch the mouse: {e}"))?;
        match SetWindowsHookExW(WH_KEYBOARD_LL, Some(keys), None, 0) {
            Ok(k) => (m, k),
            Err(e) => {
                let _ = UnhookWindowsHookEx(m);
                return Err(format!("The pipette cannot watch the keyboard: {e}"));
            }
        }
    };
    let _restore = Restore;
    unsafe {
        if let Ok(c) = LoadCursorW(None, IDC_CROSS).and_then(|c| CopyIcon(HICON(c.0))) {
            let _ = SetSystemCursor(windows::Win32::UI::WindowsAndMessaging::HCURSOR(c.0), OCR_NORMAL);
        }
    }
    let start = Instant::now();
    let mut last = POINT { x: i32::MIN, y: i32::MIN };
    let mut taken = None;
    loop {
        unsafe {
            let mut msg = MSG::default();
            while PeekMessageW(&mut msg, None, 0, 0, PM_REMOVE).as_bool() {
                let _ = TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
        }
        let mut p = POINT::default();
        let read = unsafe { GetCursorPos(&mut p) }.is_ok();
        match STATE.load(Ordering::SeqCst) {
            2 => {
                taken = read.then(|| unsafe { pixel(p) });
                break;
            }
            3 => break,
            _ => {}
        }
        if start.elapsed() > Duration::from_secs(60) {
            break;
        }
        if read && (p.x != last.x || p.y != last.y) {
            last = p;
            let (c, grid) = unsafe { around(p) };
            seen(c, grid);
        }
        std::thread::sleep(Duration::from_millis(15));
    }
    unsafe {
        let _ = UnhookWindowsHookEx(m);
        let _ = UnhookWindowsHookEx(k);
    }
    Ok(taken)
}

/// The colour of one screen pixel.
unsafe fn pixel(p: POINT) -> u32 {
    unsafe {
        let dc = GetDC(None);
        let c = rgb(GetPixel(dc, p.x, p.y).0);
        ReleaseDC(None, dc);
        c
    }
}

/// The pixel under the mouse and the `SIDE` × `SIDE` square around it.
unsafe fn around(p: POINT) -> (u32, Vec<u32>) {
    unsafe {
        let dc = GetDC(None);
        let h = SIDE / 2;
        let mut grid = Vec::with_capacity((SIDE * SIDE) as usize);
        for dy in -h..=h {
            for dx in -h..=h {
                grid.push(rgb(GetPixel(dc, p.x + dx, p.y + dy).0));
            }
        }
        ReleaseDC(None, dc);
        (grid[(h * SIDE + h) as usize], grid)
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn gdi_colours_become_rgb() {
        assert_eq!(super::rgb(0x00_33_22_11), 0x11_22_33);
        assert_eq!(super::rgb(0x00_FF_00_00), 0x00_00_FF);
    }
}
