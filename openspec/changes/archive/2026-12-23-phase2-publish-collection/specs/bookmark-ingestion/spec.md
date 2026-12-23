# Spec Delta

## MODIFIED Requirements

### Requirement: Extract every original bookmark
The ingestion SHALL read every anchor in `archive/2017/book_marks.html` in document order. It SHALL give each one a stable source index that matches the numbering in `archive/2017/extracted_links.html`, and SHALL keep the raw URL and raw title as they appear in the sanitised archive.

#### Scenario: All anchors extracted
- **WHEN** ingestion runs on `archive/2017/book_marks.html`
- **THEN** it produces 56 records, indexed 0–55, each with its href and title text

#### Scenario: Cross-check against derived file
- **WHEN** the extracted records are compared with `archive/2017/extracted_links.html`
- **THEN** every index, URL and title matches, and any mismatch is listed explicitly

#### Scenario: Sanitisation does not change identity
- **WHEN** a sanitised href is canonicalised
- **THEN** its canonical URL is identical to the canonical URL of the pre-sanitisation href

### Requirement: Canonicalise URLs
Each URL SHALL get a canonical form. YouTube watch URLs SHALL become `https://www.youtube.com/watch?v=<id>`. Known tracking parameters (`utm_*`, `imm_mid`, `cmp`, `fbclid`, `gclid`) SHALL be removed. Playlist and position parameters (`list`, `index`) SHALL be removed. Other query parameters SHALL be kept. `http` SHALL be upgraded to `https` only where the host is known to serve HTTPS.

#### Scenario: YouTube playlist context removed
- **WHEN** the URL is `https://www.youtube.com/watch?v=DSUcbPWdjRU&list=LLexampleLikedVideos000000`
- **THEN** the canonical URL is `https://www.youtube.com/watch?v=DSUcbPWdjRU`

#### Scenario: Timestamp parameter removed for canonical identity
- **WHEN** the URL is `https://www.youtube.com/watch?v=ZfKs-GDQyGs&t=200s`
- **THEN** the canonical URL is `https://www.youtube.com/watch?v=ZfKs-GDQyGs`

#### Scenario: Tracking parameters removed
- **WHEN** the URL is the O'Reilly "evolution of DevOps" link with `imm_mid` and `cmp` parameters
- **THEN** the canonical URL has neither parameter

#### Scenario: Meaningful parameter preserved
- **WHEN** the URL is a YouTube search results URL with `search_query`
- **THEN** the canonical URL keeps `search_query`

### Requirement: Account for every original bookmark
Each source index SHALL get exactly one outcome: `talk`, `talk-alternative`, `duplicate`, `resource`, or `excluded`. The outcome SHALL be derived only from `archive/2017/book_marks.html` and the `data/` YAML files, and only when reconciliation is explicitly requested. Any generated report SHALL list every index with its outcome. An `excluded` outcome SHALL carry the reason recorded in `data/excluded.yaml`.

#### Scenario: Complete accounting
- **WHEN** bookmark reconciliation runs
- **THEN** the number of accounted indices equals the number of original bookmarks (56), with no index missing or repeated

#### Scenario: Accounting survives report deletion
- **WHEN** the local `reports/` directory is deleted and reconciliation is rerun
- **THEN** the same 56-row accounting is produced, using only the archived export and `data/`

#### Scenario: Non-resource bookmark excluded with reason
- **WHEN** a bookmark is a YouTube search results page (index 0, `python david beazley`)
- **THEN** it has an entry in `data/excluded.yaml` with a reason, and it is accounted as `excluded`

## REMOVED Requirements

### Requirement: Flag personal information in the source export
**Reason**: Phase 2 removes the personal data from the archived copies instead of only flagging it.
**Migration**: See the `historical-archive` capability, requirement "Archived bookmark exports are sanitised".
