---
name: llm-extraction-user
version: 1.1.0
model_type: llmExtraction
variables:
  - careersUrl
  - companyName
  - domain
  - htmlContent
  - pageTitle
  - metaDescription
  - openGraphData
---

# User Prompt

Analyze the HTML below from the careers site and extract ONLY what is explicitly present.

Context:
- Company (if known): {{companyName}}
- Careers URL: {{careersUrl}}
- Domain hint (if any): {{domain}}
- Page title: {{pageTitle}}
- Meta description: {{metaDescription}}
- OpenGraph data (truncated to most relevant keys):
```json
{{openGraphData}}
```

HTML (body or main content):
```html
{{htmlContent}}
```

Return a single JSON object following the exact schema specified by the system prompt, including a `confidence_scores` map with values in [0..1] for each returned field.

Keep in mind that you're looking at the HTML of a careers page or a job from an ATS platform. Look for backlinks to the company's site, if any, not to the ATS's provider. Use the metadata above to confirm or disambiguate values when the body content is unclear, but never fabricate values that are missing from both the body and metadata.
