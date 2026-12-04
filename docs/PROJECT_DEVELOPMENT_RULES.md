# VISION-X Project-Wide Development Rules

This document defines the mandatory engineering standard for all 15 parts of the VISION-X project.

## Mandatory Engineering Standard (Parts 1–15)

Every development part must:

1. Use the strongest available AI coding capability permitted by the platform.
2. Use the highest available reasoning and full development mode.
3. Inspect the entire existing repository before writing code.
4. Preserve all previously completed work without destructive rewrites or duplicate apps.
5. Implement actual, complete, executable code (never only plans or stubs).
6. Maintain the fixed 4-actuator hardware architecture (`M1` Base, `M2` Shoulder, `M3` Elbow, `M4` Gripper; no PCA9685, no 5th motor).
7. Include complete automated test coverage appropriate to the implementation, using independent analytical ground truth where applicable.
8. Run all new unit and integration tests.
9. Run all previous-part regression tests.
10. Run project-wide integration checks (imports, FastAPI startup, frontend production build, Git status).
11. Fix any regressions introduced by the current part immediately.
12. Document any unresolved pre-existing or environment-related limitations honestly.
13. Report actual, observed test counts and command outputs (never fabricated).
14. Update `docs/DEVELOPMENT_STATUS.md` only after acceptance criteria pass, and identify the exact next development task.
