# AI Elite Trades Platform - 3-Stage Implementation Plan

## Executive Summary

This document outlines a **prioritized, dependency-aware implementation plan** for completing the AI Elite Trades Platform. The architecture and structure are complete; this plan focuses on implementing the remaining business logic across three strategic stages.

**Total Estimated Time:** 5-7 weeks
**Current Status:** Architecture complete, ~60% of codebase done

---

## 🎯 Stage 1: Core Signal Pipeline (2-3 weeks)

**Goal:** Establish end-to-end signal generation and delivery pipeline

**Priority:** CRITICAL - This is the core business value proposition

### 1.1 Outbox Pattern Implementation (3-4 days)
**File:** `backend/app/workers/telegram_dispatcher.py`

**Tasks:**
- Implement atomic claim logic with database leases
  - SELECT FOR UPDATE with `locked_at`, `locked_by`
  - Worker instance ID generation
  - Lease timeout handling (5 minutes)
- Implement exponential backoff retry mechanism
  - Calculate `next_retry_at` based on `retry_count`
  - Formula: `2^retry_count * base_delay` (base: 10s)
  - Max retries: 5
- Implement DEAD state transition
  - Move to DEAD after max retries
  - Admin notification on DEAD events
- Add idempotency verification
  - Check `event_key` uniqueness before processing
  - Handle duplicate detection gracefully

**Acceptance Criteria:**
- [ ] Worker claims events atomically without conflicts
- [ ] Failed events retry with exponential backoff
- [ ] Events transition to DEAD after 5 failures
- [ ] No duplicate messages sent for same `event_key`
- [ ] Stale locks released after timeout

**Testing:**
- Unit tests for claim logic
- Integration tests with multiple workers
- Stress test with 1000+ concurrent events

---

### 1.2 RapidAPI Integration (4-5 days)
**File:** `backend/app/workers/ingestion.py`

**Tasks:**
- Implement RapidAPI client
  - Base URL: `https://binance-futures-leaderboard1.p.rapidapi.com`
  - Headers: `X-RapidAPI-Key`, `X-RapidAPI-Host`
  - Endpoints: `/v2/getLeaderboardRank`, `/v2/getOtherPosition`
- Implement trader sync logic
  - Fetch top 100 traders from leaderboard
  - Upsert to `traders` table
  - Update `last_synced_at` timestamp
- Implement position fetching
  - For each active trader, fetch current positions
  - Store raw JSON in `position_snapshots.raw_data_jsonb`
  - Normalize to `position_snapshots.normalized_data_jsonb`
- Add error handling and rate limiting
  - Respect RapidAPI rate limits (100 req/day)
  - Exponential backoff on 429 errors
  - Circuit breaker on repeated failures

**Acceptance Criteria:**
- [ ] Traders synced every 60 seconds
- [ ] Position snapshots stored with raw + normalized data
- [ ] Rate limits respected
- [ ] Errors logged and handled gracefully
- [ ] Circuit breaker activates after 5 consecutive failures

**Testing:**
- Mock RapidAPI responses
- Test rate limit handling
- Test circuit breaker activation

---

### 1.3 Signal Detection Engine (5-6 days)
**File:** `backend/app/workers/signal_engine.py`

**Tasks:**
- Implement OPEN signal detection
  - New position appears (no previous snapshot)
  - Create `Signal` with status=PENDING_APPROVAL
  - Extract: symbol, side, entry_price, quantity, leverage
- Implement SCALE-IN detection
  - Position quantity increased by ≥20%
  - Entry price changed by ≥0.5%
  - Notional value increased by ≥$1000
  - Create SCALE_IN signal
- Implement CLOSE detection
  - Position disappeared (quantity=0)
  - Direction flip (LONG→SHORT or SHORT→LONG)
  - Create CLOSE signal with PnL calculation
- Implement signal event timeline
  - Create `SignalEvent` for each state change
  - Event types: CREATED, APPROVED, REJECTED, TP_HIT, SL_HIT, CLOSED
- Add deduplication logic
  - Check for existing signals with same trader+symbol+side
  - Prevent duplicate OPEN signals

**Acceptance Criteria:**
- [ ] OPEN signals detected for new positions
- [ ] SCALE-IN signals detected for position increases
- [ ] CLOSE signals detected for position closures
- [ ] Signal events recorded in timeline
- [ ] No duplicate signals created

**Testing:**
- Unit tests for each signal type
- Test edge cases (flip, partial close)
- Integration test with mock position snapshots

---

### 1.4 Telegram Bot & Forum Topics (4-5 days)
**Files:** `backend/app/workers/telegram_dispatcher.py`, new `backend/app/services/telegram.py`

**Tasks:**
- Setup Telegram bot
  - Register bot with BotFather
  - Configure webhook URL: `/api/webhooks/telegram`
  - Enable Forum Topics in group settings
- Implement topic creation
  - Create one topic per trader
  - Store `thread_id` in `telegram_topics` table
  - Topic name: trader nickname + rank
- Implement message sending
  - Send to specific topic using `message_thread_id`
  - Use HTML formatting with templates
  - Reply to previous messages for threading
- Implement message templates
  - Fetch from `message_templates` table
  - Render with Jinja2 (symbol, side, entry, TP, SL, etc.)
  - Support inline keyboards (Binance profile, TradingView)
- Store sent messages
  - Record in `telegram_messages` table
  - Link to `signal_id` and `outbox_id`
  - Store `message_id` for threading

**Acceptance Criteria:**
- [ ] Bot creates topics for new traders
- [ ] Messages sent to correct topic
- [ ] Messages threaded (reply-to) correctly
- [ ] Templates render with correct variables
- [ ] Inline keyboards work (clickable links)
- [ ] Sent messages recorded in database

**Testing:**
- Test topic creation
- Test message formatting
- Test threading logic
- Test inline keyboards

---

### 1.5 Basic Market Data (2-3 days)
**File:** `backend/app/workers/market_data.py`

**Tasks:**
- Implement Binance API client
  - Base URL: `https://fapi.binance.com`
  - Endpoint: `/fapi/v1/ticker/24hr`
  - Fetch: price, volume, 24h change
- Implement OKX API client
  - Base URL: `https://www.okx.com`
  - Endpoint: `/api/v5/market/ticker`
  - Fetch: price, volume, 24h change
- Store market snapshots
  - Upsert to `market_snapshots` table
  - Include: symbol, source (Binance/OKX), price, volume, timestamp
- Add caching
  - Cache market data in Redis (TTL: 10s)
  - Reduce API calls

**Acceptance Criteria:**
- [ ] Binance market data fetched successfully
- [ ] OKX market data fetched successfully
- [ ] Market snapshots stored in database
- [ ] Redis caching reduces API calls

**Testing:**
- Mock Binance/OKX responses
- Test caching logic
- Test data normalization

---

### Stage 1 Deliverables

✅ **End-to-End Signal Flow:**
1. RapidAPI → Position snapshots
2. Signal engine → Detect OPEN/SCALE-IN/CLOSE
3. Outbox → Queue Telegram message
4. Telegram dispatcher → Send to Forum Topic
5. Market data → Available for context

✅ **Testable System:**
- Deploy with Docker Compose
- Seed test traders
- Verify signals appear in Telegram

✅ **Monitoring:**
- Service heartbeats active
- Outbox events visible in admin UI
- Signal timeline visible

---

## 🧠 Stage 2: AI Decision Layer (1.5-2 weeks)

**Goal:** Add intelligent signal filtering with TA prefilter and GPT-4o gate

**Priority:** HIGH - Prevents bad signals from reaching users

### 2.1 TA Prefilter Implementation (3-4 days)
**File:** `backend/app/workers/gpt_decision.py` (new helper module: `backend/app/services/ta_prefilter.py`)

**Tasks:**
- Implement RSI calculation
  - Fetch 14-period price data from Binance
  - Calculate RSI using standard formula
  - Reject if RSI > 70 (overbought) or RSI < 30 (oversold)
- Implement EMA200 check
  - Fetch 200-period price data
  - Calculate EMA200
  - Reject if price too far from EMA200 (>5%)
- Implement ATR volatility check
  - Calculate 14-period ATR
  - Reject if ATR > 2x average (too volatile)
- Combine filters
  - All three must pass for signal to proceed to GPT gate
  - Log rejection reasons in `ai_decisions` table

**Acceptance Criteria:**
- [ ] RSI calculated correctly
- [ ] EMA200 calculated correctly
- [ ] ATR calculated correctly
- [ ] Signals rejected if any filter fails
- [ ] Rejection reasons logged

**Testing:**
- Unit tests for each indicator
- Test with known price data
- Test rejection logic

---

### 2.2 GPT-4o Gate Implementation (4-5 days)
**File:** `backend/app/workers/gpt_decision.py`

**Tasks:**
- Implement OpenAI API client
  - Model: `gpt-4o`
  - Temperature: 0.3 (deterministic)
  - Max tokens: 500
- Design GPT prompt
  - Include: signal details, market data, TA indicators, trader stats
  - Ask: "Should this signal be approved? Provide confidence score (0-1) and reasoning."
  - Request JSON response: `{approve: bool, confidence: float, reasoning: string}`
- Implement confidence threshold check
  - Minimum confidence: 0.85 (from settings)
  - Reject if confidence < threshold
- Implement fail-closed logic
  - Reject on API timeout (>30s)
  - Reject on API error
  - Log all decisions in `ai_decisions` table
- Implement circuit breaker
  - Track consecutive failures
  - Disable GPT gate after 10 failures
  - Send admin notification
  - Auto-recover after 1 hour

**Acceptance Criteria:**
- [ ] GPT-4o API called successfully
- [ ] Confidence score extracted from response
- [ ] Signals rejected if confidence < 0.85
- [ ] Fail-closed on errors/timeouts
- [ ] Circuit breaker activates after 10 failures
- [ ] All decisions logged in database

**Testing:**
- Mock OpenAI responses
- Test confidence threshold
- Test fail-closed behavior
- Test circuit breaker

---

### 2.3 Signal Approval Flow (2-3 days)
**Files:** `backend/app/workers/signal_engine.py`, `backend/app/workers/gpt_decision.py`

**Tasks:**
- Integrate TA prefilter into signal flow
  - After signal detection, call TA prefilter
  - If rejected, update signal status to REJECTED
  - Create SignalEvent with rejection reason
- Integrate GPT gate into signal flow
  - After TA prefilter passes, call GPT gate
  - If approved, update signal status to APPROVED
  - Create Outbox event for Telegram dispatch
- Add manual override capability
  - Admin can manually approve/reject from UI
  - Override bypasses TA/GPT checks
- Add replay capability
  - Admin can replay rejected signals through GPT gate
  - Useful for testing/debugging

**Acceptance Criteria:**
- [ ] Signals flow through TA → GPT → Approval
- [ ] Rejected signals don't reach Telegram
- [ ] Approved signals create Outbox events
- [ ] Manual override works from admin UI
- [ ] Replay functionality works

**Testing:**
- End-to-end test with mock signals
- Test rejection at each stage
- Test manual override
- Test replay

---

### Stage 2 Deliverables

✅ **Intelligent Filtering:**
- TA prefilter blocks low-quality signals
- GPT-4o gate provides AI-powered approval
- Only high-confidence signals reach users

✅ **Fail-Safe System:**
- Fail-closed on errors
- Circuit breaker prevents cascading failures
- Manual override for emergencies

✅ **Audit Trail:**
- All decisions logged in `ai_decisions` table
- Rejection reasons visible in admin UI
- Replay capability for analysis

---

## 💰 Stage 3: Billing & Admin UI (1.5-2 weeks)

**Goal:** Complete subscription flow and admin dashboard

**Priority:** MEDIUM - Required for monetization and management

### 3.1 NOWPayments Integration (3-4 days)
**Files:** `backend/app/api/webhooks.py`, new `backend/app/services/nowpayments.py`

**Tasks:**
- Implement invoice creation
  - API: `POST /v1/invoice`
  - Parameters: price_amount, price_currency, order_id
  - Store invoice in `nowpayments_invoices` table
- Implement webhook handler
  - Verify HMAC signature with IPN secret
  - Parse payment status (waiting, confirming, confirmed, finished)
  - Update invoice status in database
- Implement payment confirmation flow
  - On status=finished, activate subscription
  - Create `Subscription` record with expiration date
  - Generate Telegram invite link
  - Send invite link to user via Telegram bot
- Implement subscription expiration
  - Periodic task (daily) to check expired subscriptions
  - Update status to EXPIRED
  - Revoke Telegram access (kick from group)

**Acceptance Criteria:**
- [ ] Invoices created successfully
- [ ] Webhook signature verified correctly
- [ ] Payment confirmation activates subscription
- [ ] Invite links generated and sent
- [ ] Expired subscriptions revoked

**Testing:**
- Mock NOWPayments webhook
- Test signature verification
- Test subscription activation
- Test expiration logic

---

### 3.2 Telegram Access Control (2-3 days)
**File:** new `backend/app/services/telegram_access.py`

**Tasks:**
- Implement invite link generation
  - API: `createChatInviteLink`
  - Parameters: expire_date, member_limit=1
  - Store in `telegram_invites` table
- Implement invite link sending
  - Send via Telegram bot DM to user
  - Include subscription details (plan, expiration)
- Implement member kick
  - API: `banChatMember` then `unbanChatMember`
  - Triggered on subscription expiration
  - Log in audit logs

**Acceptance Criteria:**
- [ ] Invite links generated with 1-use limit
- [ ] Invite links sent to users
- [ ] Expired users kicked from group
- [ ] All actions logged

**Testing:**
- Test invite link generation
- Test invite link expiration
- Test member kick

---

### 3.3 Admin UI Pages (5-7 days)
**Files:** `frontend/src/app/*` (15 pages)

**Tasks:**
- **Dashboard/Overview** (1 day)
  - KPIs: active traders, signals today, approval rate, active subscribers
  - Service health cards with heartbeats
  - Kill switch toggle
  - Recent activity feed
- **Traders Management** (1 day)
  - List with pagination, search, filters
  - Detail page with stats, positions, signals
  - Enable/disable toggle
- **Signals List & Details** (1 day)
  - List with filters (status, trader, symbol, date)
  - Detail page with timeline, TA data, GPT decision
  - Manual approve/reject buttons
  - Replay button
- **Outbox Events Viewer** (0.5 day)
  - List with filters (status, event_type)
  - Retry button for failed events
  - Bulk retry for DEAD events
- **Plugins Management** (0.5 day)
  - List with enable/disable toggles
  - Test button to verify plugin functionality
- **External APIs CRUD** (0.5 day)
  - List, create, edit, delete
  - Encrypted secrets input
  - Test connection button
- **Message Templates Editor** (0.5 day)
  - List, create, edit, delete
  - HTML editor with syntax highlighting
  - Preview with sample data
- **System Settings** (0.5 day)
  - Key-value editor
  - Versioning support
  - Validation for critical settings
- **Service Health Monitor** (0.5 day)
  - Real-time heartbeat display
  - Status indicators (healthy, degraded, down)
  - Restart buttons
- **AI Decisions Viewer** (0.5 day)
  - List with filters (approve/reject, confidence)
  - Detail view with GPT reasoning
  - Confidence distribution chart
- **Users & Subscriptions** (0.5 day)
  - List with filters (active, expired)
  - Extend subscription button
  - Revoke access button
- **Plans Management** (0.5 day)
  - CRUD for subscription plans
  - Pricing, duration, features
- **Audit Logs Viewer** (0.5 day)
  - Filterable log viewer
  - Export to CSV
- **Kill Switch Control** (already in Dashboard)
- **Analytics Dashboard** (1 day)
  - Charts: signals over time, approval rate, top traders
  - Metrics: revenue, active subscribers, churn rate

**Acceptance Criteria:**
- [ ] All 15 pages functional
- [ ] CRUD operations work
- [ ] Real-time updates (WebSocket or polling)
- [ ] Responsive design
- [ ] Arabic RTL properly applied

**Testing:**
- Manual testing of all pages
- Test CRUD operations
- Test filters and search
- Test real-time updates

---

### 3.4 Audit Logging (1-2 days)
**Files:** All admin routers in `backend/app/api/admin/*`

**Tasks:**
- Implement audit log middleware
  - Intercept all admin API calls
  - Extract: admin_id, action, resource_type, resource_id, changes
  - Store in `audit_logs` table
- Add audit log creation to all mutations
  - Create, update, delete operations
  - Manual overrides (approve/reject signals)
  - Settings changes
- Implement audit log viewer in admin UI
  - Filterable by admin, action, resource, date
  - Export to CSV

**Acceptance Criteria:**
- [ ] All admin actions logged
- [ ] Audit logs immutable (no updates/deletes)
- [ ] Audit log viewer functional
- [ ] Export to CSV works

**Testing:**
- Test logging on all admin actions
- Test filtering
- Test export

---

### 3.5 Testing Suite (2-3 days)
**Files:** `backend/tests/*`

**Tasks:**
- Write unit tests
  - Models: validation, relationships
  - Services: TA prefilter, GPT gate, Telegram, NOWPayments
  - Utilities: security, encryption
- Write integration tests
  - API endpoints: auth, CRUD operations
  - Webhooks: NOWPayments, Telegram
- Write worker tests
  - Ingestion: RapidAPI sync
  - Signal engine: detection logic
  - GPT decision: approval flow
  - Telegram dispatcher: Outbox processing
- Setup CI/CD
  - GitHub Actions workflow
  - Run tests on every commit
  - Code coverage reporting

**Acceptance Criteria:**
- [ ] Unit test coverage > 80%
- [ ] Integration tests pass
- [ ] Worker tests pass
- [ ] CI/CD pipeline configured

**Testing:**
- Run full test suite
- Check coverage report
- Fix failing tests

---

### Stage 3 Deliverables

✅ **Complete Monetization:**
- NOWPayments integration working
- Subscription activation automatic
- Telegram access controlled

✅ **Full Admin Dashboard:**
- All 15 pages functional
- Real-time monitoring
- Complete CRUD operations

✅ **Production Ready:**
- Audit logging on all actions
- Comprehensive test suite
- CI/CD pipeline

---

## 📊 Implementation Timeline

| Stage | Duration | Parallel Work Possible | Dependencies |
|-------|----------|------------------------|--------------|
| **Stage 1: Core Pipeline** | 2-3 weeks | Yes (5 tasks) | None |
| **Stage 2: AI Layer** | 1.5-2 weeks | Partial (3 tasks) | Stage 1 complete |
| **Stage 3: Billing & UI** | 1.5-2 weeks | Yes (5 tasks) | Stage 1 complete, Stage 2 optional |

**Total:** 5-7 weeks with 1-2 developers

### Parallel Work Opportunities

**Stage 1:**
- Developer A: Outbox + RapidAPI + Signal Engine (backend)
- Developer B: Telegram Bot + Market Data (integrations)

**Stage 2:**
- Developer A: TA Prefilter + GPT Gate (AI logic)
- Developer B: Signal Approval Flow (integration)

**Stage 3:**
- Developer A: NOWPayments + Telegram Access (backend)
- Developer B: Admin UI Pages (frontend)
- Developer C: Audit Logging + Testing (quality)

---

## 🎯 Success Metrics

### Stage 1 Success Criteria
- [ ] 100+ traders synced from RapidAPI
- [ ] 50+ signals detected per day
- [ ] 100% of approved signals delivered to Telegram
- [ ] 0 duplicate messages
- [ ] < 5s latency from signal detection to Telegram

### Stage 2 Success Criteria
- [ ] 70%+ signals pass TA prefilter
- [ ] 50%+ signals approved by GPT gate
- [ ] < 10s GPT response time (p95)
- [ ] 0 false positives (bad signals approved)
- [ ] Circuit breaker activates on failures

### Stage 3 Success Criteria
- [ ] 100% payment confirmations processed
- [ ] 100% invite links delivered
- [ ] 100% expired subscriptions revoked
- [ ] All 15 admin pages functional
- [ ] 80%+ test coverage

---

## 🚨 Risk Mitigation

### Technical Risks

**Risk 1: RapidAPI Rate Limits**
- **Impact:** HIGH - Blocks trader sync
- **Mitigation:** Implement aggressive caching, request batching, upgrade RapidAPI plan
- **Fallback:** Manual trader addition via admin UI

**Risk 2: GPT-4o API Downtime**
- **Impact:** MEDIUM - Blocks signal approval
- **Mitigation:** Circuit breaker, fail-closed, manual override
- **Fallback:** Disable GPT gate temporarily, rely on TA prefilter only

**Risk 3: Telegram API Rate Limits**
- **Impact:** MEDIUM - Delays message delivery
- **Mitigation:** Outbox with retry, rate limiting in dispatcher
- **Fallback:** Batch messages, increase retry delays

**Risk 4: Database Deadlocks (Outbox)**
- **Impact:** HIGH - Blocks message dispatch
- **Mitigation:** Proper locking strategy, short transactions, deadlock detection
- **Fallback:** Unlock stale locks, restart workers

### Business Risks

**Risk 1: Low Signal Quality**
- **Impact:** HIGH - User churn
- **Mitigation:** Strict TA prefilter, high GPT confidence threshold (0.85)
- **Monitoring:** Track approval rate, user feedback

**Risk 2: Payment Processing Failures**
- **Impact:** MEDIUM - Revenue loss
- **Mitigation:** Webhook retry, manual payment verification
- **Monitoring:** Track payment success rate

**Risk 3: Telegram Group Spam**
- **Impact:** MEDIUM - User complaints
- **Mitigation:** Rate limiting, signal deduplication, kill switch
- **Monitoring:** Track message frequency

---

## 📝 Recommendations

### Priority Order (If Time Constrained)

1. **Must Have (Stage 1):** Core signal pipeline - this is the MVP
2. **Should Have (Stage 2):** AI filtering - prevents bad signals
3. **Nice to Have (Stage 3):** Full admin UI - can start with basic pages

### Quick Wins (1 week)

If you need a working demo in 1 week:
1. Implement Outbox pattern (2 days)
2. Mock RapidAPI with static trader data (1 day)
3. Implement basic signal detection (2 days)
4. Setup Telegram bot without Forum Topics (1 day)
5. Skip GPT gate, use simple rule-based approval (1 day)

Result: **Working signal delivery system** without AI filtering

### Staffing Recommendations

- **1 Developer:** 7 weeks (sequential)
- **2 Developers:** 4-5 weeks (parallel Stage 1 & 3)
- **3 Developers:** 3-4 weeks (parallel all stages)

### Technology Alternatives (If Issues Arise)

- **RapidAPI → Binance API Direct:** More reliable but requires trader discovery logic
- **GPT-4o → GPT-4-turbo:** Cheaper, slightly lower quality
- **Telegram Forum Topics → Regular Group:** Simpler but less organized
- **NOWPayments → Stripe:** More reliable but no crypto

---

## ✅ Acceptance Checklist

Before marking each stage complete:

### Stage 1 Checklist
- [ ] All 7 Celery workers running without errors
- [ ] Traders syncing from RapidAPI every 60s
- [ ] Signals detected and stored in database
- [ ] Outbox events processed with retry
- [ ] Messages delivered to Telegram Forum Topics
- [ ] No duplicate messages
- [ ] Service heartbeats reporting healthy
- [ ] End-to-end test passes (RapidAPI → Telegram)

### Stage 2 Checklist
- [ ] TA prefilter rejecting low-quality signals
- [ ] GPT-4o gate approving high-confidence signals
- [ ] Confidence threshold configurable via settings
- [ ] Fail-closed on errors
- [ ] Circuit breaker activates and recovers
- [ ] All decisions logged in database
- [ ] Manual override works
- [ ] Replay functionality works

### Stage 3 Checklist
- [ ] NOWPayments invoices created successfully
- [ ] Webhook signature verified correctly
- [ ] Subscriptions activated on payment
- [ ] Invite links generated and sent
- [ ] Expired subscriptions revoked
- [ ] All 15 admin UI pages functional
- [ ] Audit logging on all admin actions
- [ ] Test suite passes with 80%+ coverage
- [ ] CI/CD pipeline configured

---

## 📞 Support & Next Steps

After completing this plan, the platform will be **fully functional and production-ready**.

**Next Steps:**
1. Review this plan with stakeholders
2. Allocate development resources
3. Setup project tracking (Jira, GitHub Projects)
4. Begin Stage 1 implementation
5. Schedule weekly progress reviews

**Questions?**
- Architecture questions → Review `PROJECT_SUMMARY.md`
- Operational questions → Review `RUNBOOK.md`
- Deployment questions → Review `README.md`

---

**Document Version:** 1.0  
**Last Updated:** January 3, 2026  
**Author:** Manus AI
