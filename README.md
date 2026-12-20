# Django API and publishing

Run the [local setup](../frontend/mirava/README.md) from frontend/mirava. From the workspace root use backend/.venv/bin/python backend/manage.py for local management. In Compose use docker compose exec backend python manage.py. Settings modules are config.settings.dev, config.settings.test and config.settings.production. WSGI and ASGI default to production.

## Public interface

All listed paths are relative to the application origin and omit a trailing slash. /schema serves OpenAPI and /docs uses Swagger UI assets from jsDelivr. /health checks database reads in both apps. It returns 503 when database access fails.

| Method | Path | Semantics |
|---|---|---|
| GET | /api/v1/articles and /api/v1/articles/{slug} | Published articles due in UTC, featured first |
| GET | /api/v1/projects and /api/v1/projects/{slug} | Published projects, featured first, gallery prefetched |
| GET | /api/v1/products and /api/v1/products/{slug} | Published products |
| GET | /api/v1/landings and /api/v1/landings/{slug} | Published services and industries with published links and reading |
| GET | /api/v1/site | Copy, landing links, company, page metadata, service slots, product links, published counts, testimonials, topics and questions |
| POST | /api/v1/contact | name, phone, subject, message and optional company, email, interest and origin |
| POST | /api/v1/question | name, contact as phone or email, question |
| POST | /api/v1/consultation | name, phone, subject |
| POST | /api/v1/assistant | message up to 500 characters. Returns answer from published questions, services, projects or contact guidance |

Lists return items and meta with total, offset and limit. Offset starts at zero. Limit defaults to 20 with a maximum of 100. q accepts 2–100 characters. Articles and projects also accept category and featured=true or false. Project categories are ai, startup, services, corporate and store. Ordering then uses sort order with deterministic ties. Draft, missing and future articles return 404 on detail requests. Publication times are stored in UTC.

Submit application/json. Names require 2–120 characters, messages and questions 1–5000. Phones accept 7–15 digits including Persian digits, optional leading plus, spaces, parentheses and hyphens. Contact subjects are website, application, ai, data, consultation, estimate, assessment or other. Consultation subjects are website, app, seo (legacy), ai, automation or analytics. The website honeypot must remain empty. A new accepted request returns 201 with received true. An identical normalized payload in the same fixed ten-minute window returns 200 with the same receipt. No caller receives inquiry records or staff credentials. Invalid input returns 400 with field errors, unsupported media 415 and throttling 429. Anonymous throttles share a ten-per-hour submission budget per IP per process. Chat allows 30 per minute. Nginx adds shared edge limits across workers.

## Staff operations

1. Sign in at /admin/ with an individually assigned staff account. Grant groups the minimum view/add/change/delete model permissions. Include gallery images for project editors and questions for topic editors. Limit inquiry view and change to responders. Reserve superuser access for administration.
2. Enter verified company data, address and optional coordinates together. The map uses OpenStreetMap tiles only when configured. Review mapping provider and privacy requirements before enabling it. Service slots 1–4 correspond to the existing artwork. Company, services and page metadata take effect on save.
3. Add articles, products, projects, testimonials and FAQ topics. Give catalog entries stable ASCII slugs. Use the array examples under JSON fields. Add project gallery images with alt text inline. Toggle publication on topics and on each public question. Confirm content, media rights and consent before publishing.
4. Only public imagery belongs in uploads. JPEG, PNG and static WebP are accepted up to 5 MiB and 16 megapixels per file. Strip private metadata before upload. Media is public by URL even when an entry is unpublished. Replacements use new filenames. Delete unreferenced files only after checking references and backups.
5. The inbox stores submissions before optional email. A notification contains a reference only. Review outstanding records, select failed deliveries and run the retry action after fixing SMTP. The notified flag means SMTP acceptance. Mark handled separately. Set an organizational retention schedule for personal data and backups. Chat requests are processed without a conversation database.

Existing external FastAPI installations need a reviewed data export and field mapping, including image files and publication states. Use a fresh Django database. No legacy database was present here and no automatic production import runs.

### Persian editorial releases

Run `.venv/bin/python manage.py seed_mirava_content --dry-run` from backend after migrations. Review published demos and back up the database and uploads before applying with the same command without --dry-run. Production writes require --confirm-production. Keep site.json article order append-only because reading and related lists use one-based positions. Set cover to an existing service image number. Each new article may add reciprocal related links and join existing landing reading lists. Existing bodies, publication choices and links between existing records remain untouched. Re-running does not restore manually removed links. Review any existing slug collisions in Admin first.
