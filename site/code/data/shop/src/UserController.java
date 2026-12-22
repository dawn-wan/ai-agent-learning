package shop;

public class UserController {
    private final UserService users;

    public UserController(UserService users) {
        this.users = users;
    }

    /** GET /users?page=1 */
    public Page<User> list(String page) {
        int number = Integer.parseInt(page);
        return users.page(number, 20);
    }
}
