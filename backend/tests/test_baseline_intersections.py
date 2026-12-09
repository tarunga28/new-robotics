"""Mesh boolean evidence must never silently reclassify boundary cases as clear."""
import sys
from pathlib import Path

import pytest
trimesh = pytest.importorskip('trimesh')
pytest.importorskip('manifold3d')
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from classify_baseline_intersections import classify_pair, classify_report


def box(translation):
    mesh = trimesh.creation.box(extents=[2, 2, 2])
    mesh.apply_translation(translation)
    return mesh


def test_boolean_identifies_true_overlap_and_containment():
    result = classify_pair(box([0, 0, 0]), box([1, 0, 0]))
    assert result['classification'] == 'confirmed_mesh_volume_overlap'
    assert result['intersection_volume_mm3'] == pytest.approx(4.0)
    small = trimesh.creation.box(extents=[1, 1, 1])
    assert classify_pair(box([0, 0, 0]), small)['intersection_volume_mm3'] == pytest.approx(1.0)
    assert classify_pair(small, box([0, 0, 0]))['intersection_volume_mm3'] == pytest.approx(1.0)


def test_touching_and_separation_are_not_certified_clear():
    for delta in (2.0, 2.1):
        assert classify_pair(box([0, 0, 0]), box([delta, 0, 0]))['classification'].startswith('unresolved_')


def test_tiny_volume_is_unresolved():
    assert classify_pair(box([0, 0, 0]), box([2 - 1e-6, 0, 0]))['classification'] == 'unresolved_near_zero_volume'


def test_missing_legacy_stl_is_reported_as_unresolved(tmp_path):
    report = {
        'unexpected_collisions': [
            {
                'component_a': 'raspberry_pi_case',
                'component_b': 'gripper_body',
                'joint_configuration_deg': {},
            }
        ]
    }

    result = classify_report(report, tmp_path, 1e-4)

    assert result['classification_counts'] == {'unresolved_missing_stl': 1}
    analysis = result['records'][0]['boolean_analysis']
    assert analysis['missing_components'] == ['raspberry_pi_case', 'gripper_body']
