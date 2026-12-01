# VeritasID Voice & Tone

We sound like a forensic examiner who happens to ship an API: calm, exact,
unimpressed by hype. The reader is a developer or security lead deciding
whether to trust us with their verification pipeline.

## Principles

1. **Verdicts before adjectives.** State what the system does, then why it
   matters. "C2PA manifest verified in 142ms" beats "blazing-fast verification".
2. **Precision is the personality.** Use the actual terms — C2PA, WebAuthn,
   ROC-AUC, false-positive rate. Never dumb down; never inflate.
3. **Honest about limits.** Wave 1 verifies provenance cryptographically;
   trust_score is reserved. Say so. Trust is built by stating boundaries.
4. **Short sentences.** Fragments are fine in headlines. Body copy stays under
   ~20 words per sentence average.

## Do / Don't

| Do | Don't |
|---|---|
| "Returns a provenance verdict in one call." | "Revolutionizes how you verify media." |
| "Cryptographic proof, not a guess." | "AI-powered deepfake detection." |
| "Invalid signature. Manifest signer not trusted." | "Uh oh — something looks off!" |
| "Built for pipelines that can't afford false positives." | "Perfect for everyone." |
| "Open-core: MIT SDK, hosted API." | "Enterprise-grade, best-in-class." |

## Verdict language (API-facing copy)

| Verdict | Copy pattern |
|---|---|
| `valid` | "Signed. Manifest verified against trusted anchors." |
| `invalid_signature` | "Signature does not match the manifest. Treat as tampered." |
| `untrusted_signer` | "Signed, but the signer is not in your trust anchor set." |
| `no_manifest` | "No C2PA manifest present. Provenance unknown." |
| `unsupported_format` / `parse_error` | State the constraint plainly; offer the supported set. |

## Microcopy rules

- Errors name the constraint and the fix: "File exceeds 25MB. Compress or use
  the chunked endpoint."
- Empty states teach: "No verifications yet — POST a JPEG or PNG to
  `/v1/verify`."
- Buttons are verbs with objects: "Verify asset", "Copy request", not "Submit".
- Never use "Oops", "Whoops", exclamation marks in errors, or emoji.
