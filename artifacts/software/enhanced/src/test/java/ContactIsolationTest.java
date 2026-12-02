import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;

class ContactIsolationTest {
    private final ContactService service = new ContactService();
    private final Contact original = new Contact("C1", "Alex", "Smith", "5551234567", "10 Oak St");

    @Test
    void changesToInputAndLookupDoNotReachStorage() {
        service.addContact(original);
        original.setLastName("Jones");
        assertEquals("Smith", service.getContact("C1").getLastName());
        service.getContact("C1").setLastName("Brown");
        assertEquals("Smith", service.getContact("C1").getLastName());
    }

    @Test
    void invalidFinalFieldLeavesEntireRecordIntact() {
        service.addContact(original);
        assertThrows(IllegalArgumentException.class, () ->
                service.updateContact("C1", "Sam", "Jones", "5559876543", "x".repeat(31)));
        assertFields(service.getContact("C1"), "C1", "Alex", "Smith", "5551234567", "10 Oak St");
    }

    @Test
    void updateAcceptsExactLimitsAndReturnsDetachedContact() {
        String id = "1".repeat(10);
        service.addContact(new Contact(id, "A", "B", "0123456789", "C"));
        String first = "A".repeat(10);
        String last = "B".repeat(10);
        String address = "C".repeat(30);
        Contact result = service.updateContact(id, first, last, "0012345678", address);
        assertFields(result, id, first, last, "0012345678", address);
        result.setAddress("Elsewhere");
        assertFields(service.getContact(id), id, first, last, "0012345678", address);
    }

    @Test
    void fullUpdateRequiresAnExistingContact() {
        assertThrows(IllegalArgumentException.class, () ->
                service.updateContact("missing", "A", "B", "0123456789", "C"));
        assertEquals(0, service.getContactCount());
    }

    @Test
    void repositoryRejectsMissingReplacementAndPreservesDuplicateRecord() {
        ContactRepository repository = new InMemoryContactRepository();
        assertFalse(repository.replace(original));
        assertTrue(repository.insert(original));
        Contact duplicate = new Contact("C1", "Other", "Person", "0123456789", "Elsewhere");
        assertFalse(repository.insert(duplicate));
        assertEquals("Alex", repository.find("C1").orElseThrow().getFirstName());
    }

    private static void assertFields(Contact value, String id, String first, String last,
            String phone, String address) {
        assertEquals(id, value.getContactId());
        assertEquals(first, value.getFirstName());
        assertEquals(last, value.getLastName());
        assertEquals(phone, value.getPhone());
        assertEquals(address, value.getAddress());
    }
}
