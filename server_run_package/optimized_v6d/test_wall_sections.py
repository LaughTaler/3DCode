"""Regression tests for guide-independent wall section detection."""
from pathlib import Path
import unittest
import numpy as np
from train_model_3d import paired_surfaces
from convex_reference import fan_sections, add_convex_reference
from concave_reference import build_reference

INPUTS = Path(__file__).resolve().parents[1] / "inputs"


class TestWallSections(unittest.TestCase):
    def test_guide_invariance(self):
        mesh, normals, _, guides, _, scale, *_ = paired_surfaces(INPUTS / "CRM_70in_spread.vtk")
        reference, alpha, crease = build_reference(mesh, normals, guides, scale)
        result, beta, rows, axes, bounds = add_convex_reference(
            mesh, normals, guides, reference, alpha, crease)
        self.assertEqual(rows.shape, (158, 9))
        self.assertTrue(np.all(beta[rows] == 1))
        self.assertTrue(np.all(beta[alpha > 0] == 0))
        np.testing.assert_array_equal(result[rows], guides[rows])
        np.testing.assert_array_equal(result[alpha > 0], reference[alpha > 0])
        height = 5e-5 * sum(1.15**i for i in range(25))
        other = np.tile([1., 0., 0.], (len(normals), 1))
        rows2, axes2, bounds2 = fan_sections(mesh, normals, other, height)
        np.testing.assert_array_equal(rows2, rows)
        np.testing.assert_allclose(axes2, axes)
        self.assertFalse(np.allclose(bounds2, bounds))

    @unittest.skipUnless((INPUTS / "f6_fixed.vtk").exists(), "Historical input not installed")
    def test_old_and_new(self):
        sets = []
        for name in ("CRM_70in_spread.vtk", "f6_fixed.vtk"):
            mesh, normals, _, guides, *_ = paired_surfaces(INPUTS / name)
            rows, *_ = fan_sections(mesh, normals, guides, 5e-5 * sum(1.15**i for i in range(25)))
            sections = np.asarray(mesh.vertices)[rows].reshape(len(rows), -1)
            sets.append(sorted(map(tuple, sections.round(8))))
        self.assertEqual(len(sets[0]), len(sets[1]))
        np.testing.assert_allclose(sets[0], sets[1], atol=1e-8)


if __name__ == "__main__":
    unittest.main()
