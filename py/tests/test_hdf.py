"""0.6.7 (A32): HDF5 and NetCDF import (made-up files written here)."""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import hdf, io as dio  # noqa: E402


class Hdf(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def path(self, name):
        return os.path.join(self.dir.name, name)

    def h5(self):
        import h5py
        p = self.path("run.h5")
        with h5py.File(p, "w") as f:
            f.attrs["title"] = "Bench run"
            g = f.create_group("sensors")
            t = g.create_dataset("time", data=np.arange(5.0))
            t.make_scale("time")
            for k, v in (("temp", [20.0, 21.5, 23.0, -999.0, 26.0]), ("press", [1.0, 1.1, 1.2, 1.3, 1.4])):
                d = g.create_dataset(k, data=np.array(v))
                d.dims[0].attach_scale(t)
            g["temp"].attrs.update({"units": "degC", "long_name": "Temperature", "_FillValue": -999.0})
            g["press"].attrs["units"] = "bar"
            t.attrs["units"] = "s"
            g.create_dataset("grid", data=np.arange(6.0).reshape(3, 2))
            g.create_dataset("cube", data=np.zeros((2, 2, 2)))
            g.create_dataset("label", data=np.array([b"a", b"b"]))
            f.create_dataset("table", data=np.array([(1, 2.5), (2, 3.5)], dtype=[("n", "i4"), ("v", "f8")]))
        return p

    def test_listing_names_numeric_variables_with_units(self):
        r = dio.read_file(self.h5())
        vs = {v["name"]: v for v in r["hdf"]["vars"]}
        self.assertEqual(r["hdf"]["format"], "HDF5")
        self.assertEqual(r["hdf"]["attrs"], {"title": "Bench run"})
        self.assertEqual(set(vs), {"sensors/time", "sensors/temp", "sensors/press", "sensors/grid", "sensors/cube", "table:n", "table:v"})  # text left out
        self.assertEqual((vs["sensors/temp"]["units"], vs["sensors/temp"]["label"], vs["sensors/temp"]["dims"], vs["sensors/temp"]["shape"]), ("degC", "Temperature", ["time"], [5]))
        self.assertTrue(vs["sensors/time"]["coord"])
        self.assertNotIn("DIMENSION_LIST", vs["sensors/temp"]["attrs"])

    def test_load_with_x_units_and_fill_values(self):
        r = hdf.load(self.h5(), ["sensors/temp", "sensors/press"], "sensors/time")
        self.assertEqual(r["rows"][0], ["time", "Temperature (degC)", "press (bar)"])
        self.assertEqual(r["rows"][4], ["3.0", "", "1.3"])  # -999 is the fill value: empty
        self.assertEqual((r["xUnits"], r["yUnits"], len(r["rows"])), ("s", "", 6))
        self.assertIn("title: Bench run", r["notes"])
        self.assertIn("sensors/temp", r["notes"])
        one = hdf.load(self.h5(), ["sensors/temp"], "sensors/time")
        self.assertEqual((one["rows"][0], one["yUnits"], one["yTitle"]), (["time", "Temperature"], "degC", "Temperature"))  # one unit goes on the axis

    def test_2d_compound_and_row_numbers(self):
        p = self.h5()
        r = hdf.load(p, ["sensors/grid"])
        self.assertEqual(r["rows"][0], ["Row", "grid [1]", "grid [2]"])
        self.assertEqual(r["rows"][3], ["3.0", "4.0", "5.0"])
        r = hdf.load(p, ["table:v"], "table:n")
        self.assertEqual(r["rows"][1:], [["1.0", "2.5"], ["2.0", "3.5"]])
        with self.assertRaisesRegex(ValueError, "3 dimensions"):
            hdf.load(p, ["sensors/cube"])
        with self.assertRaisesRegex(ValueError, "No variable"):
            hdf.load(p, ["nothing"])
        with self.assertRaisesRegex(ValueError, "at least one"):
            hdf.load(p, ["sensors/time"], "sensors/time")

    def test_lengths_differ(self):
        r = hdf.load(self.h5(), ["sensors/temp", "table:v"])
        self.assertIn("different lengths", r["note"])
        self.assertEqual(r["rows"][5], ["5.0", "26.0", ""])

    def test_classic_netcdf_packed(self):
        from scipy.io import netcdf_file
        p = self.path("air.nc")
        with netcdf_file(p, "w") as f:
            f.history = "made up"
            f.createDimension("time", 3)
            t = f.createVariable("time", "f8", ("time",))
            t[:], t.units = [0.0, 1.0, 2.0], "hours since 2026-01-01"
            a = f.createVariable("air", "i2", ("time",))
            a[:] = [100, 200, -1]
            a.scale_factor, a.add_offset, a._FillValue, a.units, a.long_name = 0.5, 10.0, -1, "K", "Air temperature"
        r = dio.read_file(p)["hdf"]
        vs = {v["name"]: v for v in r["vars"]}
        self.assertEqual((r["format"], vs["time"]["coord"], vs["air"]["units"]), ("NetCDF", True, "K"))
        rows = hdf.load(p, ["air"], "time")["rows"]
        self.assertEqual(rows, [["time", "Air temperature"], ["0.0", "60.0"], ["1.0", "110.0"], ["2.0", ""]])

    def test_not_such_a_file(self):
        p = self.path("bad.nc")
        with open(p, "wb") as f:
            f.write(b"hello, world")
        with self.assertRaisesRegex(ValueError, "not an HDF5 or NetCDF file"):
            dio.read_file(p)


if __name__ == "__main__":
    unittest.main()
