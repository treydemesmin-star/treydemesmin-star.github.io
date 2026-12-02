import java.util.Optional;

/** Storage operations use detached contacts on both input and output. */
public interface ContactRepository {
    boolean insert(Contact contact);
    Optional<Contact> find(String contactId);
    boolean replace(Contact contact);
    boolean remove(String contactId);
    int size();
}
