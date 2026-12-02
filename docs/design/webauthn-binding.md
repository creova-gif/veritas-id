# WebAuthn ↔ artifact binding — design (pre-implementation)

Status: **design only** — satisfies the TODOS.md requirement that a
binding design exist before any WebAuthn code ships. Implementation is
unscheduled (Wave 3+ candidate).

## 1. The gap this closes

The 0A premise review found a two-signal gap: C2PA proves *media
provenance*; nothing proves *a registered human keyholder created or
approved this artifact*. WebAuthn attestation that only covers an API
request proves the caller controls a key — it does not bind that key to
the bytes being verified. This design binds them cryptographically.

## 2. Binding construction

A WebAuthn **assertion** (not registration attestation) signs
`authenticatorData || SHA-256(clientDataJSON)`. We bind by making the
challenge inside `clientDataJSON` a domain-separated digest of the
artifact:

```
challenge = base64url( SHA-256(
    "veritas-id/webauthn/v1"                          // domain separation
  || asset_sha256          (32B, the submitted media bytes)
  || manifest_sha256       (32B, C2PA manifest digest if present else zeros)
  || issued_at_unix        (8B BE)
  || server_nonce          (16B, single-use, from /v1/attest/options)
) )
```

Because the challenge commits to `asset_sha256`, a captured assertion
cannot be replayed against different media — the signature covers the
exact bytes. `server_nonce` prevents challenge replay across requests.

## 3. API surface

Two endpoints, both optional additions (existing `/v1/verify` unchanged):

- `POST /v1/attest/options` — body `{credential_id?}`; returns
  `publicKey` options (`challenge`, `allowCredentials`, `timeout`,
  `userVerification: "required"`). Mints and stores `server_nonce`.
- `POST /v1/verify` — extended with optional `webauthn` field:
  `{id, rawId, response:{authenticatorData, clientDataJSON,
  signature, userHandle?}}`. When present, the server verifies the
  assertion *against the same uploaded bytes* and includes an
  `attestation` block in the response.

Alternative considered — a separate `/v1/attest/verify`: rejected, it
would let callers verify an endorsement without the media context that
gives the endorsement meaning.

## 4. Server-side verification

1. Load `server_nonce` issued by `/v1/attest/options`; reject if
   unknown, expired (>5 min), or already consumed (single-use store —
   Redis when `VERITAS_RATE_LIMIT_STORAGE=redis://`, in-process dict
   for single-replica dev).
2. Parse `clientDataJSON`: require `type == "webauthn.get"`,
   `challenge` equals the expected challenge bytes recomputed from the
   uploaded asset + manifest digest + nonce, `origin` matches the
   configured RP origin allowlist.
3. Verify the assertion signature over
   `authenticatorData || SHA-256(clientDataJSON)` using the COSE key
   registered for `credential_id` (`@simplewebauthn/server` per SPEC
   stack — never hand-rolled).
4. Require `userVerification == true` in `authenticatorData` flags —
   a key that merely exists is not a verified human.
5. Check `signCount` regression only as a soft signal (synced
   passkeys legitimately regress); never hard-fail on it alone.

## 5. What gets stored / returned

Stored per credential (registration is a separate, later flow — see §7):
`credential_id`, COSE public key, `aaguid`, transports, created_at,
owning account. **Never** private key material (impossible anyway — it
never leaves the authenticator).

Response addition — attestation is reported, not folded into
`trust_score` in v1:

```json
"attestation": {
  "status": "valid|invalid|absent",
  "credential_id_hash": "sha256:...",
  "aaguid": "...",
  "user_verified": true,
  "challenge_bound_to": "asset_sha256+manifest_sha256"
}
```

`credential_id` is a public identifier but we still hash it in
responses to avoid turning the API into a credential-enumeration
oracle.

## 6. Trust-score interaction (explicitly deferred)

ADR-0002 defines `trust_score = w_prov·provenance + (1−w_prov)·authenticity`.
An endorsement is a *third* signal (keyholder approval), not provenance
or authenticity. Folding it in requires an ADR-0002 amendment and a new
gate criterion — v1 reports `attestation.status` alongside
`trust_score` and lets callers weight it. This keeps the evaluated
score formula stable.

## 7. Open items before implementation

- **Credential registration flow** — who issues `allowCredentials`?
  Ties to the deferred API-key/account work; v1 can ship with a
  single-tenant allowlist (env-configured credential IDs) for design
  partners.
- **RP ID / origin** — must be fixed per deployment
  (`VERITAS_RP_ID`, `VERITAS_ORIGINS` allowlist).
- **Library** — `@simplewebauthn/server` is TS; our API is Python.
  Options: (a) a thin Node sidecar for assertion verification, (b) a
  Python port (`webauthn` PyPI lib exists but is less maintained),
  (c) verify in the client SDK and have the server trust a signed
  verification receipt — **rejected**: the server must verify, not
  trust. Decision needed at implementation time; sidecar keeps the
  Python core clean.
- **Attestation vs assertion** — v1 uses assertions only (prove key
  possession per-request). Registration-time attestation (prove the
  authenticator is genuine hardware) is a later hardening step;
  document that self-attested credentials are accepted in v1.

## 8. Threat notes

- Replay: prevented by single-use nonce + artifact-bound challenge.
- Phishing: `origin` allowlist + `userVerification=required`.
- Downgrade: attestation is additive; its absence never weakens the
  existing C2PA/ML verdict.
- Privacy: credential IDs and AAGUIDs are pseudonymous; no user
  identity is collected in v1.
