# Prompt Shaping

Use this shape before calling `stitch-ui`:

- Goal: what the page or component must do
- Style: visual tone and layout direction
- Constraints: viewport, brand, density, mobile-first, accessibility requirements
- Output expectation: return code, not prose

Prompt template:

```text
Goal: <goal>
Style: <style>
Constraints: <constraint 1>; <constraint 2>
Output: Return code only for the generated UI.
```
