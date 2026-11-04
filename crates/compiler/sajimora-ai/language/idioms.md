# Canonical Sajimora Idioms & Coding Patterns

## 1. Schema Evolution (Bidirectional Compatibility)
```sajimora
define schema User version 2:
    id is UUID
    email is Email
    display_name is Text (previously "name" in version 1)
    role is Role, default Member

    upcast from version 1 as v1:
        set display_name to v1.name
        set role to Role.Member

    downcast to version 1:
        set name to self.display_name
```

## 2. Microservice Endpoint with Handled Failures
```sajimora
define service UserService using database as db (read, write):
    to get user from GET "/api/users/{id: UUID}" -> returns User or ApiError:
        find record in db.users where id is id into found_user
            otherwise fail with ApiError.NotFound("User not found")
        return found_user
```

## 3. Pure Standalone Functions & Loops
```sajimora
define record Vector2D:
    x as Int
    y as Int

to dot_product with a as Vector2D, b as Vector2D -> returns Int:
    return (a.x * b.x) + (a.y * b.y)
```

