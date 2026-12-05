package io.freedriver.app.appliances;

import jakarta.enterprise.context.ApplicationScoped;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.time.Instant;
import java.util.UUID;
import java.util.logging.Level;

@ApplicationScoped
public class ApplianceAudit {

    private static final Logger log = LoggerFactory.getLogger(ApplianceAudit.class);
    private static final java.util.logging.Logger lists = java.util.logging.Logger.getLogger(ApplianceAudit.class.getName());

    public void record(Event event) {
        log.info(line(event));
    }

    /**
     * One record per list entry and per cancel. Caller-controlled fields stay on the event.
     * The message is a fixed word, so a name that contains CR or LF does not open a second record.
     */
    public void recordList(ListEvent event) {
        lists.log(Level.INFO, "audit command-list", event);
    }

    static String line(Event event) {
        String subject = event.subject() == null ? "" : event.subject();
        return "audit appliance when=%s instance=%s appliance=%s on=%s commandId=%s result=%s subject=%s"
                .formatted(
                        event.when(),
                        event.instanceId(),
                        event.applianceName(),
                        event.on(),
                        event.commandId(),
                        event.result(),
                        subject);
    }

    public record Event(
            Instant when,
            UUID instanceId,
            String applianceName,
            boolean on,
            String commandId,
            String result,
            String subject) {

        public Event {
            if (subject != null && subject.isBlank()) {
                subject = null;
            }
        }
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
