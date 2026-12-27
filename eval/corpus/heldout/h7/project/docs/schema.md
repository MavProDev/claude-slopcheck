# The schema

A JSON file; comments are allowed.

```json
{
  "name": "shop",
  "settings": {
    "server.port": { "type": "number", "default": 3000, "min": 1, "max": 65535 },
    "db.password": { "type": "string", "secret": true, "required": true }
  }
}
```

`name` is used to find settings files and to build the prefix of environment
variables (`SHOP_`). Set `envPrefix` for a different prefix. Settings are named
by their full path. A setting cannot also be a group.

## Types

| Type | Accepts |
| --- | --- |
| `string` | text; numbers and booleans are turned into text |
| `number` | numbers, also written as text |
| `boolean` | `true`/`false`, `yes`/`no`, `on`/`off`, `1`/`0`, in any case |
| `path` | a file or directory name, turned into an absolute path |
| `list` | an array, or text with commas between the items |

A relative `path` starts from the directory of the settings file that contains
it, no matter which directory you run in and whether you read the setting itself
or a setting that refers to it. In defaults, the environment and flags it starts
from the working directory.

## Options

- `default`: used when no layer sets a value. It is checked like any other
  value.
- `required`: it is an error when nothing sets a value.
- `secret`: see below.
- `choices`: the allowed values. For a list, the allowed items.
- `min`, `max`: limits for a number, both included.
- `items`: `string` (the default) or `number`, for a list.
- `env`: the exact name of the environment variable, without the prefix added.
- `description`: shown by `explain`.

An option that is not listed here is an error.

## Secrets

The command line prints `******` for a secret unless you pass
`--reveal` to `show` or `get`. A setting that refers to a secret is masked too, also when it does so through a
third setting. When a secret is invalid, the
error leaves out its value.
