# Study Session Schema

## V6 classroom checkpoint, 14 December 2026

Session stores name, level, subject, topic, syllabus, minutes, mode, notes, teaching and instructions. The syllabus field keeps the original editor text. The structured_syllabus list records titles, parent paths, occurrence counts, full headings and assigned session numbers. Generated sections can also carry the model interpretation, objective and roadmap. The current session_number starts at one. The scheduler uses an estimated cost for depth, beginner level and complex headings. A complete supported differentiation chapter is available for review even if the teaching estimate exceeds the budget. General generation defers excess headings. Estimates have no measured learning guarantee.

Under the configured data directory, classroom/last.json holds the most recent plan. Plain text annotations are keyed by a digest of name, subject, topic, syllabus and notes language. They are local files, not encrypted profiles. Session JSON stores time, slide index, questions and observed actions. Audio is not persisted by the UI. The controlled benchmark saves synthetic clips separately.
