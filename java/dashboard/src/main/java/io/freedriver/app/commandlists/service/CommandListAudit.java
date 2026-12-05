package io.freedriver.app.commandlists.service;

import jakarta.enterprise.context.ApplicationScoped;

import java.time.Instant;
import java.util.UUID;
import java.util.logging.Logger;

/**
 * One record per list entry and per cancel. Caller-controlled fields are encoded into the line,
 * so a CR or LF in a name cannot open a second record.
 */
@ApplicationScoped
public class CommandListAudit {

    private static final Logger log = Logger.getLogger(CommandListAudit.class.getName());

    public void record(ListEvent event) {
        log.info(line(event));
    }

    /** The one line a log file holds. */
    public static String line(ListEvent event) {
        String subject = event.subject() == null ? "" : event.subject();
        return "audit command-list when=%s instance=%s appliance=%s id=%s result=%s subject=%s"
                .formatted(
                        clean(String.valueOf(event.when())),
                        clean(String.valueOf(event.instanceId())),
                        clean(event.applianceName()),
                        clean(event.id()),
                        clean(event.result()),
                        clean(subject));
    }

    /** Drops CR, LF and tab, and keeps the line short. A blank value stays empty. */
    static String clean(String value) {
        if (value == null || value.isBlank()) {
            return "";
        }
        StringBuilder out = new StringBuilder(Math.min(value.length(), 160));
        for (int i = 0; i < value.length() && out.length() < 160; i++) {
            char c = value.charAt(i);
            if (c == '\r' || c == '\n' || c == '\t') {
                continue;
            }
            out.append(c);
        }
        return out.toString().strip();
    }

    public record ListEvent(
            Instant when,
            UUID instanceId,
            String applianceName,
            String id,
            String result,
            String subject) {

        public ListEvent {
            if (subject != null && subject.isBlank()) {
                subject = null;
            }
        }
    }
}
