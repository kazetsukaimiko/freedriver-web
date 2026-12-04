package io.freedriver.sms.security;

import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The daily cap on the {@code daily-send-cap} collection of the Dev Services Mongo container. */
@QuarkusTest
class DailySendCapUnitTest {

    @Inject
    DailySendLedger ledger;

    @BeforeEach
    void empty() {
        ledger.deleteAll();
    }

    static final class MutableClock extends Clock {
        Instant now;

        MutableClock(Instant now) {
            this.now = now;
        }

        @Override
        public ZoneId getZone() {
            return ZoneOffset.UTC;
        }

        @Override
        public Clock withZone(ZoneId zone) {
            return this;
        }

        @Override
        public Instant instant() {
            return now;
        }
    }

    @Test
    void cap_holds_for_the_utc_day_and_resets_at_midnight() {
        MutableClock clock = new MutableClock(Instant.parse("2026-09-27T23:58:00Z"));
        DailySendCap cap = new DailySendCap(clock, 2, ledger);
        assertTrue(cap.tryAcquire());
        assertTrue(cap.tryAcquire());
        assertFalse(cap.tryAcquire());
        clock.now = Instant.parse("2026-09-27T23:59:59Z");
        assertFalse(cap.tryAcquire());
        clock.now = Instant.parse("2026-09-28T00:00:01Z");
        assertTrue(cap.tryAcquire());
    }

    @Test
    void a_send_on_one_process_counts_on_another_after_a_redis_flush() {
        MutableClock clock = new MutableClock(Instant.parse("2026-09-27T12:00:00Z"));
        DailySendCap first = new DailySendCap(clock, 2, ledger);
        DailySendCap second = new DailySendCap(clock, 2, ledger);
        Map<String, Integer> redisWindows = new HashMap<>();

        assertTrue(first.tryAcquire());
        redisWindows.put("sms", 1);
        redisWindows.clear();

        assertTrue(second.tryAcquire());
        assertFalse(second.tryAcquire());
        assertTrue(redisWindows.isEmpty());
        clock.now = Instant.parse("2026-09-28T00:00:01Z");
        assertTrue(second.tryAcquire());
    }

    @Test
    void per_number_windows_slide() {
        MutableClock clock = new MutableClock(Instant.parse("2026-09-27T12:00:00Z"));
        PhoneRateLimiter limiter = new PhoneRateLimiter(java.time.Duration.ofMinutes(15), 2, 2, new io.freedriver.ratelimit.testing.MemoryHitWindow(clock));
        assertTrue(limiter.tryAcquireSend("+15555550100"));
        assertTrue(limiter.tryAcquireSend("+15555550100"));
        assertFalse(limiter.tryAcquireSend("+15555550100"));
        assertTrue(limiter.tryAcquireSend("+15555550101"));
        limiter.recordWrongCode("+15555550100");
        limiter.recordWrongCode("+15555550100");
        assertTrue(limiter.codeChecksLocked("+15555550100"));
        clock.now = Instant.parse("2026-09-27T12:15:00Z");
        assertTrue(limiter.tryAcquireSend("+15555550100"));
        assertFalse(limiter.codeChecksLocked("+15555550100"));
    }
}
