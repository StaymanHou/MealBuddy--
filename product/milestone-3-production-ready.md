# Milestone 3: Production-Ready Features (DRAFT)

**Status**: 📝 Draft - Not Yet Planned
**Priority**: P0 - Required for production beta
**Timeline**: TBD (estimated 2-3 weeks after Milestone 2)
**Dependencies**: Milestone 2 (Testing Framework) must be complete

---

## 🎯 Objective

Make MealBuddy safe, reliable, and delightful enough for real families to use in daily life. This milestone focuses on critical safety features, core UX improvements, and operational reliability.

**Core Philosophy**: Every feature in this milestone must be validated using the testing framework from Milestone 2 to ensure quality and prevent regressions.

---

## 📋 Scope Overview

This milestone is divided into 3 tracks, prioritized by impact:

### Track 1: Critical Safety Features 🚨
**Must-have before any public beta**

1. **Dietary Restriction Enforcement** (POST_MVP 1.1)
   - Post-generation validation tool to scan meal plans for allergens
   - Strengthen agent prompts with explicit restriction enforcement
   - 100% pass rate on dietary restriction test scenarios
   - Safety-critical: One allergic reaction = catastrophic trust failure

### Track 2: Core UX Improvements ✨
**Significantly improve user satisfaction**

2. **Response Acknowledgment for Long Operations** (POST_MVP 2.4)
   - Immediate acknowledgment: "收到！正在规划，大约需要2-3分钟..."
   - Typing indicator during processing
   - Progress updates for operations >1 minute
   - **Impact**: Currently users wait 3-5 min in silence → poor experience

3. **Timezone Handling** (POST_MVP 2.3)
   - Ask for timezone during onboarding
   - Store timezone in family profile
   - Use for contextual understanding ("明天晚饭", "这周末")
   - **Impact**: Critical for accurate temporal references

### Track 3: Operational Reliability 🛠️
**Ensure system stability and maintainability**

4. **Data Retention and Rotation Rules** (POST_MVP 5.4)
   - Keep last 10 conversations only
   - Archive old meal plans (>2 weeks old)
   - Prevent unbounded data growth
   - Session detection and archiving
   - **Impact**: Prevents storage bloat, keeps costs predictable

5. **Enhanced Error Recovery** (POST_MVP 5.3)
   - Retry logic for API failures (Google Drive, LLM)
   - Graceful degradation for rate limits
   - User-friendly error messages (hide technical details)
   - Automatic recovery where possible
   - **Impact**: Users should rarely see errors

---

## 🎯 Success Criteria

### Safety
- ✅ Dietary restriction tests: 100% pass rate (validated via Milestone 2 framework)
- ✅ Zero safety incidents in internal testing
- ✅ Multi-allergen scenarios handled correctly

### User Experience
- ✅ Response acknowledgment: <5s for initial reply
- ✅ Timezone: 95%+ correct temporal understanding
- ✅ Users report feeling "heard" during long operations

### Reliability
- ✅ Error rate: <2% of interactions result in errors
- ✅ Data retention: No storage bloat over 30-day period
- ✅ Recovery: 95%+ of transient errors auto-recover

### Testing
- ✅ All features validated via Milestone 2 test scenarios
- ✅ New test scenarios added for new features
- ✅ Regression tests pass at 95%+ rate

---

## 🔗 Dependencies

### Prerequisites
- ✅ Milestone 1: MVP Complete
- ✅ Milestone 2: Testing Framework Complete (BLOCKING)

### Why Milestone 2 is Blocking
1. **Dietary Restriction Enforcement** requires comprehensive test scenarios to validate safety
2. **Prompt Changes** need A/B testing framework to ensure improvements
3. **Error Recovery** needs reproducible failure scenarios
4. **Quality Assurance** impossible without statistical validation

Without Milestone 2, we're "flying blind" - can't prove that safety features actually work.

---

## 📦 Detailed Feature Breakdown

### Feature 1: Dietary Restriction Enforcement

**Problem Statement**:
Current agent sometimes includes allergens in meal plans despite user explicitly stating allergies. Example from testing: User said "我不吃花生，过敏" but meal plan included 宫保鸡丁 with 花生米.

**Proposed Solution (3-phase approach)**:

**Phase 1: Validation Tool (Primary)**
- Create `validate_meal_plan` tool that agent must call before saving meal plan
- Tool scans all ingredients against family allergens
- Returns list of violations
- Agent must regenerate if violations found
- **Effort**: 3-4 hours
- **Effectiveness**: 95%+

**Phase 2: Prompt Strengthening (Defense-in-depth)**
- Make dietary restrictions **mandatory** in agent backstory
- Add explicit "NEVER include" statements for each allergen
- Add multiple enforcement checkpoints in prompts
- **Effort**: 1-2 hours
- **Effectiveness**: Additional 5% (combined 99%+)

**Phase 3: Validation via Testing**
- Run all 10 dietary restriction scenarios from Milestone 2
- Target: 100% pass rate across 5 runs per scenario
- Iterate on prompts/validation until threshold met
- **Effort**: 2-4 hours iteration

**Acceptance Criteria**:
- ✅ `validate_meal_plan` tool implemented and tested
- ✅ Agent prompts updated with explicit restrictions
- ✅ Dietary restriction test scenarios: 100% pass rate
- ✅ Manual testing with common allergens confirms safety

**Risk**: LLM may still hallucinate or miss edge cases
**Mitigation**: Multiple validation layers, comprehensive testing, manual review before beta

---

### Feature 2: Response Acknowledgment for Long Operations

**Problem Statement**:
Meal plan generation takes 3-5 minutes. Users see no feedback during this time and may think the bot is unresponsive or crashed.

**Proposed Solution**:

1. **Immediate Acknowledgment**
   - Detect when user requests long operation (meal planning)
   - Send immediate reply: "收到！正在为你规划本周食谱，这需要2-3分钟，请稍候..."
   - Show typing indicator

2. **Progress Updates** (optional, if time allows)
   - Send update after 1 minute: "进度50%，正在优化营养搭配..."
   - Requires async processing architecture

3. **Completion Notification**
   - Clear indication when done
   - "✅ 食谱规划完成！已经为你准备好了这周的7天21餐..."

**Implementation Approach**:
- Add pre-processing check in `telegram_bot.py`
- Detect keywords: "规划", "食谱", "meal plan"
- Send acknowledgment before calling crew
- Maintain typing indicator with `ChatAction.TYPING`

**Effort**: 2-3 hours

**Acceptance Criteria**:
- ✅ Users see acknowledgment within 5 seconds of request
- ✅ Typing indicator shows throughout processing
- ✅ Clear completion message
- ✅ User testing confirms improved perceived responsiveness

---

### Feature 3: Timezone Handling

**Problem Statement**:
Bot uses server time (Beijing time) for all users. This causes confusion for temporal references like "明天晚饭" or "这周末" if user is in different timezone.

**Proposed Solution**:

1. **Onboarding**
   - During `/start`, ask: "你在哪个时区？(例如: 北京时间 GMT+8)"
   - Or: "你现在几点？" and calculate timezone
   - Store in family profile: `timezone: "Asia/Shanghai"`

2. **Context Calculation**
   - In `crew_factory.py`, use family timezone for date/time context
   - Calculate meal periods based on local time
   - "明天" means tomorrow in user's timezone

3. **Update Command**
   - `/timezone` command to update timezone
   - Agent can also update via conversation

**Implementation Approach**:
- Add `timezone` field to family profile schema
- Update `crew_factory.py` context calculation
- Add timezone detection logic
- Test with multiple timezones

**Effort**: 4-6 hours

**Acceptance Criteria**:
- ✅ Timezone asked during onboarding
- ✅ Stored in family profile
- ✅ Temporal references calculated correctly
- ✅ Context & memory test scenarios pass with timezone variations

---

### Feature 4: Data Retention and Rotation Rules

**Problem Statement**:
All data stored indefinitely without cleanup. Conversation history, old meal plans, and feedback accumulate unbounded, leading to storage bloat and performance degradation.

**Proposed Solution**:

**Conversation History**:
- Keep only last 10 messages per chat
- OR detect session boundaries (24-hour gap) and archive old sessions
- Archive to separate file: `conversation_history_archive.json`

**Meal Plans**:
- Keep current week + next week in `meal_plans.json`
- Archive older plans to `meal_plans_archive.json`
- Retain archives for 3 months for pattern analysis

**Cooking Feedback**:
- Keep all feedback (valuable for learning)
- Aggregate quarterly stats

**Implementation Approach**:
- Add `rotate_data()` method to `ChatDataManager`
- Call rotation on every data save (if threshold met)
- Session detection: check timestamp gaps
- Test with long conversation histories

**Effort**: 1-2 days

**Acceptance Criteria**:
- ✅ Conversation history limited to 10 recent messages
- ✅ Old meal plans archived automatically
- ✅ Archives accessible if needed
- ✅ Storage size stays bounded over time

---

### Feature 5: Enhanced Error Recovery

**Problem Statement**:
API failures (Google Drive, LLM) cause user-facing errors. Users see technical stack traces or generic "something went wrong" messages.

**Proposed Solution**:

1. **Retry Logic**
   - Google Drive API: 3 retries with exponential backoff
   - LLM API: 2 retries with backoff
   - Log all retries for monitoring

2. **Graceful Degradation**
   - If Drive API fails after retries: cache in memory, retry later
   - If LLM API fails: "抱歉，我现在有点忙，请稍后再试"
   - Never show stack traces to users

3. **User-Friendly Messages**
   ```python
   ERROR_MESSAGES = {
       "drive_api_failure": "暂时无法保存数据，请稍后重试",
       "llm_api_failure": "我现在思考有点慢，请稍等片刻",
       "rate_limit": "请求太频繁了，请稍等30秒再试",
   }
   ```

4. **Logging and Monitoring**
   - Log all errors with context
   - Track error rates
   - Alert if error rate >5%

**Implementation Approach**:
- Add retry decorators to API calls
- Centralize error handling in bot
- Create user-friendly error message mapping
- Test with simulated failures

**Effort**: 3-4 days

**Acceptance Criteria**:
- ✅ Transient errors auto-recover 95%+ of time
- ✅ Users never see technical error messages
- ✅ All errors logged with context
- ✅ Error scenarios tested via framework

---

## 🧪 Testing Strategy

**Principle**: Every feature must be validated via Milestone 2 framework before release.

### New Test Scenarios to Add

1. **Dietary Restrictions** (add 5 more scenarios)
   - Edge cases with implicit ingredients
   - Dish names that typically contain allergens
   - Cross-contamination concerns

2. **Response Acknowledgment** (3 scenarios)
   - Long operation receives acknowledgment
   - Typing indicator maintained throughout
   - Completion notification sent

3. **Timezone** (5 scenarios)
   - Different timezones calculate correctly
   - Temporal references accurate
   - DST transitions handled

4. **Data Retention** (3 scenarios)
   - Old conversations archived
   - Old meal plans archived
   - Data retrieval from archives works

5. **Error Recovery** (5 scenarios)
   - Transient API failures recover
   - User sees friendly messages
   - Data consistency maintained

**Total New Scenarios**: ~20
**Combined with Milestone 2**: ~70 total scenarios

---

## 📅 Estimated Timeline (Post-Milestone 2)

### Week 1: Safety + Core UX
- Days 1-3: Dietary restriction enforcement + validation
- Days 4-5: Response acknowledgment
- Days 6-7: Timezone handling + testing

### Week 2: Reliability + Polish
- Days 1-2: Data retention rules
- Days 3-4: Enhanced error recovery
- Days 5: Integration testing (run full test suite)
- Days 6-7: Bug fixes and polish

### Week 3: Validation + Documentation (Optional buffer)
- Days 1-2: Comprehensive testing with all scenarios
- Days 3-4: Documentation updates
- Days 5-7: Internal beta testing, final polish

**Total: 2-3 weeks depending on complexity**

---

## 🚫 Explicitly Out of Scope

These are valuable but deferred to future milestones:

- ❌ Database migration (Google Drive sufficient for beta)
- ❌ Image recognition (complex, not critical)
- ❌ Multi-language support (focus on Chinese first)
- ❌ Proactive reminders (requires cron jobs)
- ❌ Nutrition analytics dashboard (premature)
- ❌ Meal plan editing (can iterate based on beta feedback)
- ❌ Long message handling (low priority, rare issue)
- ❌ Parallel message processing (not needed until scale)

These will be considered for Milestone 4+ based on beta user feedback.

---

## 💡 Success Metrics

### Pre-Launch Validation
- ✅ All test scenarios pass thresholds (95%+ binary, 8/10 quality)
- ✅ Internal testing: 10+ days with no critical bugs
- ✅ Safety validation: 100+ dietary restriction tests, zero failures

### Beta Launch Metrics (Future)
- User retention: >60% daily active in first month
- Safety incidents: Zero allergen violations
- Error rate: <2% of interactions
- User satisfaction: >4.0/5.0 rating

---

## 🔄 Future Milestones (Beyond Milestone 3)

**Milestone 4: Beta Launch & Monitoring** (Draft)
- Recruit 5-10 beta families
- Monitoring and alerting infrastructure
- Feedback collection workflow
- Weekly check-ins with users

**Milestone 5: Feature Enhancements Based on Feedback** (Draft)
- Decouple meal plan and shopping list
- Meal plan editing capabilities
- More natural date understanding
- Proactive reminders

**Milestone 6: Scale Preparation** (Draft)
- Database migration (PostgreSQL/MongoDB)
- Parallel message processing
- Caching layer
- Performance optimization

---

## 📝 Open Questions

1. **Dietary Restriction Validation**: Should we use LLM-as-judge as second validation layer, or trust automated scanning?

2. **Response Acknowledgment**: Should we implement progress updates, or just initial acknowledgment?

3. **Timezone**: Ask explicitly during onboarding, or infer from conversation patterns?

4. **Data Retention**: 10 conversations sufficient, or should we keep more?

5. **Error Recovery**: What's acceptable error rate before alerting? 2%? 5%?

These will be answered during detailed planning before Milestone 3 starts.

---

## 📚 References

- `POST_MVP_ENHANCEMENTS.md` - Detailed enhancement descriptions
- `PROGRESS.md` - MVP completion and known issues
- `product/milestone-2-testing-framework.md` - Testing framework overview

---

**Document Version**: 0.1 (DRAFT)
**Last Updated**: 2025-11-04
**Status**: Draft - detailed planning TBD after Milestone 2 completion
**Next Review**: After Milestone 2 is complete
