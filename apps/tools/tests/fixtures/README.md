# Fixtures for the fake facts server

One answer for each typed outcome of `GET /v1/facts/fees` (R-022), and one more for a
`not_available` whose `reason` is null (contract §11.7).

They were written by hand on 2 December 2026 from the contract's examples (§2, §3.1, §7) and from
the backend's `FeeEndpointTest`, which says what each field holds: the row's fields, `matched` as
`{to, how}` for a name and `{value, ignored}` for the amount. **They were not recorded from a
running `facts-service`**, and the `needs_input` answer has no example anywhere, so its body is
the contract's shape and nothing more.

The door passes an answer through unchanged. Its tests therefore need the shapes, and compare
what comes out of MCP with these files, value for value. The figures in them are the synthetic
tariff's and are data for a test, not something the door knows.

| File | Call the fake facts server answers with it |
|---|---|
| `ok.json` | `service=send to M-Pesa`, `amount=3000` |
| `clarify.json` | `service=pesalnk` |
| `needs_input.json` | `service=send money` |
| `not_listed.json` | `service=send to mobile wallet`, `provider=MTN MoMo` |
| `not_available.json` | `service=send to M-Pesa`, `amount=75000` |
| `not_available_no_reason.json` | `service=PesaLink`, `amount=1000000` |
