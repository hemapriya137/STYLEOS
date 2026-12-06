# Styling and AI services

The local Stylist ranks compatible combinations of owned, available garments. It scores colors, occasion, favorite colors, temperature, compatibility and novelty. The UI displays the factor breakdown. Recent usage is represented by wear counts. No model or external provider is called.

Image preparation uses Pillow to validate input, normalize orientation, resize, re-encode to WebP and sample a dominant color. This sample can include the background. Category and other garment attributes are editable user inputs. Provider adapters for language, embeddings, segmentation, OCR, speech and virtual try-on are outstanding.
