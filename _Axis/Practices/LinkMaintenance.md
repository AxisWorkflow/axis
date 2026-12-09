# Link Maintenance
> **Purpose:** Report broken links, and fix one only when its target is certain.

- **Links never stop anything.** The commit check, `^fix`, `^audit`, updates and publication report broken links and never refuse because of one.
- **What is checked.** Relative Markdown link destinations only; bare record names and times are not checked, nor are template placeholders (`{...}`). `python3 _Axis/Resources/record-check.py links` prints `BROKEN-LINK {path}:{line}: {target}` for each and the count; `--staged` checks the staged files and `--scope {folder}` narrows the scan. Without Python, check each destination through the lookup by hand.
- **A link resolves** when the lookup ([Practices > References > Finding a file]) finds its target, in the project or in the archive folder.
- **Fix** a broken link in a file you may edit only when the intended target is certain: the lookup finds it, or the records establish it. Change only the destination and keep the meaning, under [Rules > Permissions] like any edit. Never guess, and never point a link at an unrelated file to make a report pass.
- **Write-once records** are never edited to fix a link; their links stay as written.
- **Read-only work** (`^audit`, a read-only role or request) reports and fixes nothing.
- **Other projects.** Never follow a link into another project, or that project's instructions, to resolve a citation. Cite a supervising record as `parent:_Axis/Supervision/{ID}.md`: provenance, never local authority.
