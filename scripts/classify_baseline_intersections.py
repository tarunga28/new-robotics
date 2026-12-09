#!/usr/bin/env python3
"""Re-evaluate recorded sampled surface hits using native STL solid booleans.

A nonzero, watertight intersection volume is evidence of volumetric overlap,
not a physical measurement or penetration depth. Empty/tiny/error results are
unresolved; they are never used to waive collision failures.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np
import trimesh
import validate_cad_geometry as cad
import validate_collision_clearance as collision


def classify_pair(mesh_a, mesh_b, minimum_volume_mm3=1e-4):
    for name, mesh in (("a", mesh_a), ("b", mesh_b)):
        if not mesh.is_watertight or not mesh.is_volume:
            return {"classification": "unresolved_invalid_solid", "reason": f"{name} is not a watertight, consistently oriented positive-volume solid"}
    try:
        solid = trimesh.boolean.intersection([mesh_a, mesh_b], engine="manifold", check_volume=True)
        if solid is None or len(solid.faces) == 0:
            return {"classification": "unresolved_no_boolean_volume", "reason": "Empty boolean intersection; touching, numerical failure or a detector error cannot be distinguished"}
        if not solid.is_watertight or not np.isfinite(solid.volume):
            return {"classification": "unresolved_invalid_boolean", "reason": "Boolean output is non-watertight or non-finite"}
        volume = abs(float(solid.volume))
        if volume <= minimum_volume_mm3:
            return {"classification": "unresolved_near_zero_volume", "reason": "Boolean intersection at or below numeric volume threshold; touching and small interference are unresolved", "intersection_volume_mm3": volume}
        return {"classification": "confirmed_mesh_volume_overlap", "intersection_volume_mm3": volume}
    except Exception as exc:
        return {"classification": "unresolved_boolean_error", "reason": f"{type(exc).__name__}: {exc}"}


def classify_report(report, stl_dir, min_volume):
    meshes = {}
    constants = cad.parse_scad_constants()
    records = []
    cache = {}
    for hit in report['unexpected_collisions']:
        a, b = hit['component_a'], hit['component_b']
        missing_meshes = [name for name in (a, b) if not (stl_dir / f'{name}.stl').is_file()]
        if missing_meshes:
            analysis = {
                'classification': 'unresolved_missing_stl',
                'missing_components': missing_meshes,
                'reason': 'Current checkout has no STL export for one or more components in this preserved baseline.',
            }
            records.append({**hit, 'boolean_analysis': analysis})
            continue
        for name in (a, b):
            if name not in meshes:
                meshes[name] = trimesh.load_mesh(stl_dir / f'{name}.stl', force='mesh')
        cfg = {k: math.radians(v) for k, v in hit['joint_configuration_deg'].items()}
        transforms = collision.compute_component_world_transforms(cfg, constants)
        key = (a, b, transforms[a].tobytes(), transforms[b].tobytes())
        if key not in cache:
            ma, mb = meshes[a].copy(), meshes[b].copy()
            ma.apply_transform(transforms[a]); mb.apply_transform(transforms[b])
            cache[key] = classify_pair(ma, mb, min_volume)
        records.append({**hit, 'boolean_analysis': cache[key]})
    counts = Counter(r['boolean_analysis']['classification'] for r in records)
    by_pair = defaultdict(Counter)
    for r in records:
        by_pair[f"{r['component_a']}__vs__{r['component_b']}"][r['boolean_analysis']['classification']] += 1
    return {
        'baseline_source': 'Run #54 supplied collision_clearance_report.json',
        'analysis_meshes': 'native OpenSCAD STLs regenerated from current checkout in CI',
        'tolerance_volume_mm3': min_volume,
        'fabrication_ready': False,
        'classification_counts': dict(counts),
        'classification_by_pair': {k: dict(v) for k, v in sorted(by_pair.items())},
        'records': records,
        'limitations': ['Only previously detected pairs and poses are re-evaluated.', 'Pairs with components absent from the current STL inventory remain unresolved, not clear.', 'Boolean overlap measures mesh intersection volume, not penetration depth, physical clearance, or physical contact.', 'Empty or small boolean results remain unresolved and do not prove touching or separation.', 'No swept-volume, real-hardware, or continuous self-collision proof.', 'Results depend on the exact STL inputs and Manifold floating-point boolean behavior.'],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--stl-dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--volume-tolerance', type=float, default=1e-4)
    a = p.parse_args()
    if not math.isfinite(a.volume_tolerance) or a.volume_tolerance < 0:
        p.error('volume tolerance must be finite and nonnegative')
    report = json.loads(a.baseline.read_text())
    if report.get('total_unexpected_collisions_found') != len(report.get('unexpected_collisions', [])):
        raise ValueError('Baseline report is truncated or inconsistent')
    result = classify_report(report, a.stl_dir, a.volume_tolerance)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2) + '\n')
    print('::notice title=Baseline boolean classifications::' + json.dumps(result['classification_counts'], sort_keys=True))
    for pair, counts in result['classification_by_pair'].items():
        print('::notice title=Baseline pair::' + pair + ' ' + json.dumps(counts, sort_keys=True))


if __name__ == '__main__':
    main()
