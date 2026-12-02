import java.util.Objects;
import java.util.function.Consumer;

public class ContactService {
    private final ContactRepository repository;

    public ContactService() {
        this(new InMemoryContactRepository());
    }

    public ContactService(ContactRepository repository) {
        this.repository = Objects.requireNonNull(repository);
    }

    public void addContact(Contact contact) {
        if (contact == null) {
            throw new IllegalArgumentException("Contact cannot be null");
        }
        if (!repository.insert(contact)) {
            throw new IllegalArgumentException("Contact ID must be unique");
        }
    }

    public Contact getContact(String contactId) {
        return repository.find(contactId).orElseThrow(ContactService::missingContact);
    }

    public void deleteContact(String contactId) {
        if (!repository.remove(contactId)) {
            throw missingContact();
        }
    }

    public int getContactCount() {
        return repository.size();
    }

    public void updateFirstName(String id, String value) {
        edit(id, candidate -> candidate.setFirstName(value));
    }

    public void updateLastName(String id, String value) {
        edit(id, candidate -> candidate.setLastName(value));
    }

    public void updatePhone(String id, String value) {
        edit(id, candidate -> candidate.setPhone(value));
    }

    public void updateAddress(String id, String value) {
        edit(id, candidate -> candidate.setAddress(value));
    }

    public Contact updateContact(String id, String first, String last, String phone, String address) {
        return edit(id, candidate -> {
            candidate.setFirstName(first);
            candidate.setLastName(last);
            candidate.setPhone(phone);
            candidate.setAddress(address);
        });
    }

    private Contact edit(String id, Consumer<Contact> change) {
        Contact candidate = getContact(id);
        change.accept(candidate);
        if (!repository.replace(candidate)) {
            throw missingContact();
        }
        return candidate;
    }

    private static IllegalArgumentException missingContact() {
        return new IllegalArgumentException("Contact ID not found");
    }
}
