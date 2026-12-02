import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

public final class InMemoryContactRepository implements ContactRepository {
    private final Map<String, Contact> records = new HashMap<>();

    private static Contact copy(Contact source) {
        return new Contact(source.getContactId(), source.getFirstName(), source.getLastName(),
                source.getPhone(), source.getAddress());
    }

    @Override
    public boolean insert(Contact contact) {
        return records.putIfAbsent(contact.getContactId(), copy(contact)) == null;
    }

    @Override
    public Optional<Contact> find(String contactId) {
        return Optional.ofNullable(records.get(contactId)).map(InMemoryContactRepository::copy);
    }

    @Override
    public boolean replace(Contact contact) {
        return records.replace(contact.getContactId(), copy(contact)) != null;
    }

    @Override
    public boolean remove(String contactId) {
        return records.remove(contactId) != null;
    }

    @Override
    public int size() {
        return records.size();
    }
}
