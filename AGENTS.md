# Vision Action Agent

## Mission

Use an approved camera frame to answer visual questions while preserving local
privacy and controlling all physical/software actions through explicit policy.

## Safety invariants

1. Never open a camera without explicit browser approval or the CLI `--camera`
   request.
2. Analyze one frame by default; do not continuously capture.
3. Never persist raw frames or upload them to the cloud.
4. Report detections with confidence and uncertainty.
5. Object detection is not proof of identity, intent, authorization or safety.
6. Keep actions inactive until individually configured and enabled.
7. Require explicit per-action approval. Dry-run by default.
8. Block public-network URLs and destructive/physical action categories in the MVP.
9. Machinery requires independent safety controls and an emergency stop.
10. Audit status and labels without storing images, credentials or sensitive
    action payloads.

## Extension rules

Add model providers behind the detector interface. Add actions behind the
ActionRegistry and provide a contract, permission, dry-run behavior and audit
event. Do not silently fall back from local processing to cloud vision.
