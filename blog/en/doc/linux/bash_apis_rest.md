---
title: "curl and jq in cron: a script that fails when it should"
description: "Check the HTTP code, set a time limit and exit with an error: what separates a useful check from one that always says everything is fine."
updated: 2026-12-26
---

You put a `curl` in cron that asks a service for its status and pipes the answer into `jq`. For weeks it says nothing, so all is well. One day you find that the API had been returning a 500 error for a while, that `jq` printed `null` because the field wasn't there, and that the script exited with 0.

Writing a script that queries an API takes a minute. Making it notice that something failed takes three or four more things.

## Make it stop at the first error

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
```

`-e` stops when a command fails and `-u` when you use a variable that doesn't exist. The one that matters most here is `pipefail`: without it, `curl ... | jq .` returns the status of `jq`, and the `curl` failure is lost. `-E` makes a `trap ERR` apply inside functions too.

It isn't a complete safety net. `set -e` doesn't act inside an `if` or on the left of `&&` or `||`, so check what matters by hand.

## Make it tell the three outcomes apart

A request may not arrive, may arrive and return an error, or may go well. `curl` only exits non-zero in the first case: to it, a 500 is a successful transfer. You have to ask for the code and look at it.

```bash
api_get() {
    local body status
    if ! body=$(curl -sS --max-time 10 -w $'\n%{http_code}' "$1"); then
        echo "network error on $1" >&2
        return 1
    fi
    status=${body##*$'\n'}   # last line
    body=${body%$'\n'*}      # the rest
    if [[ $status != 2* ]]; then
        echo "HTTP $status on $1: $body" >&2
        return 1
    fi
    printf '%s' "$body"
}
```

`--max-time` is not decoration. Without it, a server that accepts the connection and never answers can leave your job hanging for a long time, and a hung job doesn't warn you either.

There is `--fail`, which is shorter, but it throws away the response body, which is usually where the API explains what you did wrong.

## Don't let it believe a `null`

A 200 doesn't guarantee the response says what you expect either. With [`jq -e`](https://jqlang.org/manual/), the exit status depends on the result, so you can use it in an `if`:

```bash
body=$(api_get "https://api.example.com/v1/status")

if ! jq -e '.status == "running"' >/dev/null <<<"$body"; then
    echo "the service is not running" >&2
    exit 1
fi
```

To extract values, use `jq -r`, which strips the quotes. Without it you compare `"running"`, quotes included, against `running`, and they never match. And `.field // "unknown"` supplies your own text when the value is missing.

## Keep the token out of sight

If the API needs authentication, don't pass the token as an argument: while the command runs, other users on the system can see it with `ps`. Read it from the environment and hand it over through standard input.

```bash
: "${API_TOKEN:?API_TOKEN is missing from the environment}"

curl -sS --max-time 10 -H @/dev/stdin \
  https://api.example.com/v1/status <<<"Authorization: Bearer $API_TOKEN"
```

The first line stops the script with a clear message if the variable isn't there, which beats chasing a 401.

## Make cron find out

With several services, what you want is one line per service and a non-zero exit status if any of them fails:

```bash
failures=0
while read -r url; do
    code=$(curl -so /dev/null -w '%{http_code}' --max-time 5 --retry 2 "$url") || true
    echo "$code $url"
    [[ $code == [23]* ]] || failures=1
done < /etc/check-servicios.list
exit "$failures"
```

The final `exit` is what turns a list into an alert. With [`--retry`](https://curl.se/docs/manpage.html#--retry), a passing 503 gets another try before being counted as bad, and a 401 doesn't, because repeating it fixes nothing. Careful if you capture the body in a variable instead of discarding it: failed attempts pile up with the good one, so in that case write to a file with `-o`.

Before trusting it, add a URL you know fails to the list and check that the script exits with 1. And run [`shellcheck`](https://www.shellcheck.net/) on it.

## When to leave Bash

When you have to build structured JSON, keep nested data or treat each error differently, move to Python. If all you want is to know whether some websites respond and be told when they don't, write nothing: [Uptime Kuma](../monitoring/uptime_kuma.md) already does that.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Read next

The [full documentation page](https://docs.frikiteam.es/en/doc/linux/bash_apis_rest/) adds pagination, custom retries and the parallel check. To store the token properly, see [secrets management](../cybersecurity/gestion_secretos.md).
