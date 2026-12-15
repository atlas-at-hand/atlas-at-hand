---
name: release
description: Release procedure with validation gates, the atomic manifest switch, and rollback. Use when building, validating, publishing or rolling back a release, or changing the release pipeline.
---

# Release

Source rules: `docs/spec.md` sections 5 (Release pipeline) and 6 (Licences). A release is an immutable set of tiles, feature data and metadata. One **manifest** names that set, and one pointer selects the live manifest.

## Steps

1. **Pin the inputs.** List every source asset by checksum, the git commit of the transformation code, and the Docker image digest. A build that depends on anything unpinned stops here.

2. **Build into a new prefix.** Write all outputs under `releases/<version>/` in object storage. Never write into an existing release prefix.

3. **Run the validation gates.** All of them must pass:
   - Dates. Every record has a valid time in astronomical years, intervals have start <= end, and the original chronology fields are present (see the `chronology` skill).
   - Geometry. Every vector geometry is valid, and every repaired geometry carries its flag.
   - Coverage. Coverage tables exist for every layer, region and period (see the `uncertainty-display` skill).
   - Citations. Every record resolves to a source with a licence and citation text.
   - Publication. The release contains nothing from a source with publication blockers (`atlas sources`). Every catalogue product in it has `publishable: true`. Exports also leave out sources whose licence forbids them. Every product lists the terms of all its inputs, and the site shows the credit `NOTICE.md` requires.
   - Evidence. Every record has an evidence class and an uncertainty state.

   Done when every gate passes on the full release. A sample is not enough.

4. **Write the manifest.** Include the version, every asset path with its checksum, the source versions, the code commit, the image digest, and the previous release version.

5. **Test in staging.** Point staging at the new manifest. Run Playwright against the globe, flat map and text view, including both poles and one date between snapshots. The site is static, so there is no server to load-test. Check the first-load size budget instead.

6. **Switch.** Update the live pointer to the new manifest in one write. Asset paths contain the version, so the CDN needs no purge. Only the pointer has a short cache lifetime.

## Rollback

Point the live pointer back at the previous manifest. Keep every published release prefix. Share links carry a release version, so old releases stay served for as long as those links should work.
