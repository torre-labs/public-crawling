---
name: llm-extraction-user
version: 1.2.0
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

Read the source below and extract the company information it explicitly supports.

Check all fields before answering: company name, website, LinkedIn, X/Twitter,
Facebook, headquarters, industry, company size, and company description. Include
each supported field and return `null` for each unsupported field.

Context:

- Company, if known: {{companyName}}
- Careers URL: {{careersUrl}}
- Domain hint: {{domain}}
- Page title: {{pageTitle}}
- Meta description: {{metaDescription}}
- OpenGraph data:

```json
{{openGraphData}}
```

Public source content:

```html
{{htmlContent}}
```

Return only the JSON object required by the system prompt.
