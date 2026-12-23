# Spec Delta

## Purpose

Turns the original Chrome bookmark export into clean, deduplicated records and traces every original bookmark to an explicit outcome, so that nothing is dropped silently.

## ADDED Requirements

### Requirement: Extract every original bookmark
The ingestion SHALL read every anchor in `book_marks.html` in document order. It SHALL give each one a stable source index that matches the numbering in `extracted_links.html`, and SHALL keep the raw URL and raw title.

#### Scenario: All anchors extracted
- **WHEN** ingestion runs on `book_marks.html`
- **THEN** it produces 56 records, indexed 0–55, each with its original href and title text

#### Scenario: Cross-check against derived file
- **WHEN** the extracted records are compared with `extracted_links.html`
- **THEN** every index, URL and title matches, and the report lists any mismatch explicitly

### Requirement: Clean bookmark titles
The cleaned title SHALL have HTML entities decoded, leading notification counters such as `(1) ` removed, and platform affixes such as ` - YouTube`, ` on Vimeo`, `PyVideo.org · `, ` - O'Reilly Media`, ` : Internet Archive` removed. Runs of whitespace SHALL become single spaces and the title SHALL be trimmed. The raw title SHALL stay available for traceability.

#### Scenario: Notification prefix and suffix stripped
- **WHEN** the raw title is `(1) Modern Python patterns and idioms by Alex Martelli - YouTube`
- **THEN** the cleaned title is `Modern Python patterns and idioms by Alex Martelli`

#### Scenario: Non-ASCII characters preserved
- **WHEN** the raw title is `«Elegant Solutions for Everyday Python Problems» Nina Zakharenko, Venmo - YouTube`
- **THEN** the cleaned title keeps the guillemets and contains no `- YouTube` suffix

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

### Requirement: Deduplicate by canonical URL
Bookmarks that share a canonical URL, or differ only in a URL fragment, SHALL merge into one record. The record SHALL list every contributing source index.

#### Scenario: Same video bookmarked twice
- **WHEN** source indices 15 and 29 both canonicalise to `youtube.com/watch?v=ZfKs-GDQyGs`
- **THEN** one record exists, and both indices are recorded as its sources

#### Scenario: Fragment-only difference
- **WHEN** source indices 6 and 7 differ only by `#being-pythonic`
- **THEN** they merge into one resource record

### Requirement: Identify the same talk across platforms
Records with different URLs that are the same recording or talk SHALL merge into one talk. They merge only when speaker and title match and the event matches or is consistent. The URL chosen as primary SHALL follow the primary-URL preference in `curated-dataset`, and the others SHALL become alternative URLs. A merely similar talk SHALL NOT be merged.

#### Scenario: pyvideo and YouTube copies of one talk
- **WHEN** index 13 (pyvideo, Luciano Ramalho, PyCon US 2016) and index 50 (YouTube, same title and speaker) are compared
- **THEN** they become one talk with one primary URL and one alternative URL

#### Scenario: Different talks with similar themes stay separate
- **WHEN** "I love being Pythonic" (PyCon UK 2016) and "On Being Pythonic" (Peter Lovett) are compared
- **THEN** they stay two separate talks

### Requirement: Account for every original bookmark
Each source index SHALL get exactly one outcome: `talk`, `talk-alternative`, `duplicate`, `resource`, or `excluded`. The outcome SHALL be derived only from `book_marks.html` and the `data/` YAML files. The generated report SHALL list every index with its outcome. An `excluded` outcome SHALL carry the reason recorded in `data/excluded.yaml`.

#### Scenario: Complete accounting
- **WHEN** the report is generated
- **THEN** the number of accounted indices equals the number of original bookmarks (56), with no index missing or repeated

#### Scenario: Accounting survives report deletion
- **WHEN** the local `reports/` directory is deleted and the report script is rerun
- **THEN** the same 56-row accounting is produced, using only the original files and `data/`

#### Scenario: Non-resource bookmark excluded with reason
- **WHEN** a bookmark is a YouTube search results page (index 0, `python david beazley`)
- **THEN** it has an entry in `data/excluded.yaml` with a reason such as "search query, not a resource", and the report notes it as a manual-review lead

### Requirement: Flag personal information in the source export
The Phase 1 report SHALL list personal or identifying data found in the original HTML files, with each location and a recommended action. The original files SHALL NOT be modified in this phase.

#### Scenario: Liked-videos playlist identified
- **WHEN** a URL contains a `list=LL…` parameter
- **THEN** the report flags it as revealing the owner's YouTube channel, names both files that contain it, and recommends removal before publication

#### Scenario: Originals untouched
- **WHEN** Phase 1 completes
- **THEN** `git diff` shows no change to `book_marks.html`, `extracted_links.html`, `parse_video_links.ipynb` or `README.md`
