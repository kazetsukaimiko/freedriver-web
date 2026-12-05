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

    /** The one line a log file holds. Appliance and id are quoted so a name cannot add fields. */
    public static String line(ListEvent event) {
        String subject = event.subject() == null ? "" : event.subject();
        return "audit command-list when=%s instance=%s appliance=%s id=%s result=%s subject=%s"
                .formatted(
                        plain(String.valueOf(event.when())),
                        plain(String.valueOf(event.instanceId())),
                        quote(event.applianceName()),
                        quote(event.id()),
                        plain(event.result()),
                        plain(subject));
    }

    /** A quoted value. Quote, backslash, CR, LF and tab are escaped, not deleted. */
    static String quote(String value) {
        return "\"" + escape(value) + "\"";
    }

    /**
     * Escapes characters that would break one log line. Other characters stay, including spaces.
     * The encoded text is capped at 160 characters and never ends on a cut escape.
     */
    static String escape(String value) {
        if (value == null || value.isEmpty()) {
            return "";
        }
        StringBuilder out = new StringBuilder(Math.min(value.length() + 8, 160));
        for (int i = 0; i < value.length(); i++) {
            String encoded = switch (value.charAt(i)) {
                case '\\' -> "\\\\";
                case '"' -> "\\\"";
                case '\r' -> "\\r";
                case '\n' -> "\\n";
                case '\t' -> "\\t";
                default -> String.valueOf(value.charAt(i));
            };
            if (out.length() + encoded.length() > 160) {
                break;
            }
            out.append(encoded);
        }
        return out.toString();
    }

    /** An unquoted field. Controls are escaped so they cannot open a second record. */
    static String plain(String value) {
        return escape(value);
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
