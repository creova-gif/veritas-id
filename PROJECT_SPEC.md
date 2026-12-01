# VeritasID: Cryptographic Identity, Deepfake Detection & Internet Trust Layer

- **Model:** Open-Core (MIT SDK + Hosted /v1/verify API)
- **Thesis Alignment:** #57 Human Verification, #58 Deepfake Detection, #59 Identity Infra, #60 Internet Trust Layer
- **Full Google Doc Spec:** [VeritasID: Cryptographic Identity, Deepfake Detection & Internet Trust Layer](https://docs.google.com/document/d/1iVnIt1N3He7pKTr1060meqkXACddo8YsD7HvqJJJr3Q/edit?usp=drivesdk&ouid=110227624285917376281)
- **Portfolio Strategy:** [00 - Startup & Open-Source Cross-Project Strategy](https://docs.google.com/document/d/12Wpg5mMGnjnl2uhMBTOR0QqRzQj8kwfzTLpvLoRuB5Q/edit?usp=drivesdk&ouid=110227624285917376281)

## 1. Goal & Problem
Prove whether media, voice, or an agent/API request originated from a verified human or authorized AI agent via C2PA + WebAuthn + multi-modal deepfake scoring.

## 2. Target Customer (ICP) & Monetization
B2B developer platforms, video/podcast SaaS tools, fintech KYC/onboarding teams, newsrooms ($0.002/verification or $199/mo).

## 3. Tech Stack
Rust (c2pa-rs/ring -> WASM/PyO3), TypeScript (@simplewebauthn), Python FastAPI, PyTorch/NIM detectors, GCP Cloud Run, Firestore.

> **Deferral status (2026-12-01):** Wave 1 ships Python FastAPI + c2pa-python
> only. Rust/WASM, WebAuthn, PyTorch/NIM detectors, and Firestore are
> deferred — see TODOS.md + docs/adr/0001-python-only-wave1.md. Pricing
> figures in §2 are hypotheses pending a cost model (PEND-03), not claims.

## 4. Evaluation & Acceptance Thresholds
p95 C2PA verify < 150ms; >= 0.96 ROC-AUC on FaceForensics++/ASVspoof; <= 1% false-positive rate on compressed authentic media.

## 5. Key Architectural Decision (ADR-001)
Pair cryptographic provenance (C2PA + WebAuthn) with ML deepfake detection rather than relying on ML detectors alone.

## 6. Day 1–5 Quickstart
- [ ] Initialize sdk/ (Rust/Python), api/ (FastAPI), and docs/THREAT_MODEL.md
- [ ] Implement C2PA manifest signing & verification for JPEG/PNG assets
- [ ] Expose POST /v1/verify returning cryptographic status + trust score
- [ ] Ship a 10-asset demo comparing Signed vs. Tampered/Unverified outputs
