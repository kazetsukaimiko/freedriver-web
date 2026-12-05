package io.freedriver.dashboard.commandlists.impl.jackson;

import io.freedriver.dashboard.model.api.ApplianceCommandEntryRequest;
import io.freedriver.dashboard.model.api.ApplianceCommandListRequest;
import jakarta.validation.Valid;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;

import java.util.stream.Collectors;

/**
 * A route for the reader tests. The command-list route itself is not in this module.
 * {@code @Valid} applies the #755 limits; the reader only parses.
 */
@Path("/command-list-probe")
public class CommandListProbe {

    @POST
    @Consumes(MediaType.APPLICATION_JSON)
    @Produces(MediaType.TEXT_PLAIN)
    public String post(@Valid ApplianceCommandListRequest body) {
        return body.commands().stream().map(CommandListProbe::entry).collect(Collectors.joining(";"));
    }

    private static String entry(ApplianceCommandEntryRequest command) {
        return command.applianceName() + ":" + command.on() + ":" + command.delay() + ":" + command.immediate();
    }
}
