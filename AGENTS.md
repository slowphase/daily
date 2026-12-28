# Working on daily.

This is the public [slowphase/daily](https://github.com/slowphase/daily) distribution. Treat all tracked content and commit metadata as public.

- Read [README.md](README.md), [development](docs/development.md) and the relevant installation, privacy, security and backup guides first. Check the working tree and preserve unrelated work.
- Update the affected guides alongside changes to behaviour, configuration, dependencies or deployment. Record user-facing changes in the changelog. Preserve the existing Compose, CI, tagging and release procedures.
- Test and verify the change. Check documentation links for guide edits. For code, run `python -m pytest -q` and the applicable browser and isolated Compose checks in the development guide. Report skipped checks.
- Review staged files, outgoing commits and author metadata before committing or pushing. Use only fictional entries, fixtures and screenshots. Exclude real journal content, credentials, private configuration, host details, databases, backups and runtime output.
- Commit completed work with a meaningful message. Confirm the push URL and public visibility. Push only reviewed changes authorised for public distribution to the intended branch of slowphase/daily. Never include unrelated work or force-push. Obtain explicit approval before publishing further application changes or issuing a release.
- Compare local HEAD with the matching branch from `git ls-remote --heads origin` and check CI before reporting completion. Report divergence or pending checks accurately.
