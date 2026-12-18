---
name: app-delivery
description: Implement and verify an end-to-end feature.
---

# Implement and verify an end-to-end feature

1. Take one acceptance example through the actual public entry point. Identify affected consumers, tenants, locales and existing data.

2. Build the smallest releasable increment. Test successful, denied, duplicate, interrupted and concurrent operations where material. Test integration contracts on both sides.

3. Use a disposable data store for tests. Record artifact identity, environment, commands, observed results and known gaps. Ask the owner about material scope changes.
