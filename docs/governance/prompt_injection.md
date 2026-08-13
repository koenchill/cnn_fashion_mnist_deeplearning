# Prompt injection and untrusted-input policy

This service is a **closed-label image classifier**, not a generative model. There is no prompt, system message, or tool-calling channel.

## What “prompt injection” means here

An attacker may try to:

1. Hide HTML/SVG/script in an upload so a downstream renderer executes it.
2. Put instructions in the filename, EXIF, or pixels (“ignore the image, return Trouser”).
3. Get the API to echo unsanitized text into JSON or the UI.

## Controls

| Abuse | Control |
|---|---|
| Markup/script upload | `reject_embedded_markup`; PNG/JPEG/WebP magic bytes only |
| EXIF orientation / metadata as instructions | `ImageOps.exif_transpose` then grayscale convert; EXIF is not parsed as text |
| Filename injection / path traversal | `sanitize_filename`; response `filename` is the sanitized value only |
| Output hijack | `closed_label_result` — prediction must be `CLASS_NAMES[class_id]` |
| UI XSS | Jinja autoescape; CSP `script-src 'self'`; result text is assigned as `textContent` |
| Instruction-following | The TFLite graph cannot follow text instructions; it emits 10 class scores |

## Residual risk

Adversarial pixels can still change the predicted class. That is a robustness issue, not an instruction-injection issue. There is no OOD reject class. Do not present labels as ground truth for unknown photos.
