# Zero-medium final pass remediation

This pass targets the residual medium findings from the last static review.

## Implemented changes

1. Account email delivery no longer activates reset, verification or admin step-up tokens before SMTP delivery succeeds. Token hashes are stored in the durable outbox metadata and are activated only in the post-commit delivery transaction after successful SMTP send. Delivery failure clears related token state and minimizes the destination email reference.
2. Stale tokenized outbox rows are reconciled by the retention job. Redacted tokenized messages cannot be retried without the raw token and are failed safely instead of leaving active tokens behind.
3. Access and refresh tokens now carry a logical session id (`sid`) and token-scoped `auth_time`. Admin step-up is carried in the replacement access token as `admin_step_up_at`, so a step-up in one browser session no longer unlocks another session for critical admin actions.
4. Admin step-up challenges are bound to the current session id. Verification from another session fails and is audited as high severity.
5. Admin step-up challenge issuance now has cooldown/lockout controls and no longer resets attempts by blindly issuing a new active challenge. Excess failed attempts invalidate the challenge and set a temporary lockout.
6. `REQUIRE_ADMIN_STEP_UP` and `REQUIRE_STRONG_ADMIN_MFA` are separated. The legacy `REQUIRE_ADMIN_MFA` flag remains only as a backward-compatible alias for step-up, avoiding false representation of email OTP as strong MFA.
7. Registration now has a response-time floor similar to password reset to reduce account enumeration by timing, while keeping the generic client response for duplicate registration.
8. Public token-confirmation endpoints are handled as origin-checked JSON token flows rather than cookie-session CSRF flows, avoiding failures caused by stale browser cookies.
9. Login response now includes effective account/plan state so the frontend does not temporarily rely on raw `tipo_plano`.
10. Bootstrap super admin no longer receives unnecessary premium entitlement.
11. Redis server now reads a mounted Redis config secret instead of materializing a generated config with password under `/tmp`.
12. Nginx media edge limits were raised to reduce false positives for legitimate HLS playback behind NAT, and HSTS is made conditional on TLS-forwarded requests.
13. Purge failures are logged instead of silently suppressed.

## Notes

Strong administrator MFA is still represented as a separate future control (`REQUIRE_STRONG_ADMIN_MFA`). The currently implemented production control is session-bound admin step-up by email OTP. If strong MFA is required, implement TOTP/WebAuthn/passkey enrollment and verification before enabling that flag.
