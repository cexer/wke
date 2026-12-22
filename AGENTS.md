# WKE repository guidelines

## Release versions

Use four numeric components in the form `AA.BB.CC.DD`. Choose the highest applicable change category and increment its component. Keep the other components unchanged unless the maintainer specifies a different version.

| Component | Increment for |
| --- | --- |
| AA | Architectural changes |
| BB | Major new features |
| CC | Small features and improvements |
| DD | Bug fixes |

For example, adding DevTools is a major new feature. The release after `1.2.1.5` is `1.3.1.5`.

Keep the file and product versions in `wke/wke.rc` synchronized with the documentation. The public `wkeGetVersion()` function reports only AA and BB, packed as `(AA << 8) | BB`. Keep those constants in `wke/wke.cpp` in sync.

Build Release x64, update the SDK DLL and import library, then create and verify `dist/WKE-AA.BB.CC.DD-x64.zip` before pushing. Use `vAA.BB.CC.DD` for the matching Git tag. Run GUI tests on a private desktop without activating windows on the user's desktop.
