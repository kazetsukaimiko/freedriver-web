package io.freedriver.app.commandlists.service;

import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

class CommandListMintTest {

    @Test
    void an_id_that_is_already_pending_is_minted_again() {
        UUID taken = UUID.fromString("00000000-0000-4000-8000-000000000001");
        UUID fresh = UUID.fromString("00000000-0000-4000-8000-000000000002");
        Set<String> pending = new HashSet<>();
        pending.add(taken.toString());
        UUID[] next = {taken, fresh};
        int[] calls = {0};
        UUID minted = CommandListService.mint(pending, () -> next[calls[0]++]);
        assertEquals(fresh, minted);
        assertFalse(pending.contains(minted.toString()));
    }
}
