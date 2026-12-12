# Folder classification and review cards

**Status:** normative folder-card policy, clarified by the Owner on 11 December 2026.

## Classification rule

- Clean, homogeneous subtrees roll up to the highest unambiguous parent. They produce zero child cards.
- Files excluded automatically, symlinks and hygiene paths remain in survey metadata. They never become folder cards.
- Create a folder card only when the folder itself is genuinely ambiguous or a parent contains a mixed-category conflict that cannot be represented by a clean roll-up.
- Preserve the evidence behind the decision and allow explicit splits when the contents require them.

Examples of card-worthy cases include a genuinely ambiguous archive such as `D:\Techno\archive`, or a mixed parent such as `D:\Techno\Design Theory` when it contains clear third-party PDF subfolders alongside a conflicting internal Markdown file.

## Stored-card cleanup is a separate operation

A stored-card cleanup dry run describes existing card records that are candidates for safe quarantine. Its candidate percentage is not a fresh-scan false-positive rate. Accepted cards must be preserved. Any cleanup must preserve the candidate IDs, paths and hashes in a quarantine manifest.
