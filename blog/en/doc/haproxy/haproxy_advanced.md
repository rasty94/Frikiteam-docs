---
title: "Your backend is broken and HAProxy keeps sending people to it"
description: "Why a TCP check is not enough, how to remove a server based on what it really answers and what to read in the log when users see a 503."
updated: 2026-12-26
---

The balancer has been running for months: two servers, `check`, round-robin. One day one of them starts returning 500 for everything and half of your users put up with it for hours. HAProxy has not noticed a thing.

It is not a balancer bug. `server app1 10.0.0.11:8080 check` only opens a TCP connection and closes it, so it asks whether something is listening. A server with an exhausted connection pool, or with a badly deployed application, is still listening.

## Ask over HTTP

```haproxy
backend app
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2
```

Now a server has to answer 200 to stay in. `fall 3` avoids ejecting it over a single stumble and `rise 2` avoids it going in and out nonstop.

How good this is depends on what `/healthz` does. If it always returns 200, you are back to the TCP check by a longer route. It has to test what that server needs in order to serve. With one caution: if it checks a database that all of them share and the database hiccups, they all fail at once and you are left with no server at all. I would keep in the check what belongs to each node, and watch the shared parts with monitoring.

If you need to send headers in the probe, `Host` for example, use `http-check send`. The syntax of these lines has changed between versions, so look at the [documentation](https://docs.haproxy.org/) for yours (`haproxy -v`) before copying examples.

## And watch the real traffic too

Seconds pass between probes, and users keep arriving during those seconds. HAProxy can also pay attention to the responses it is already seeing:

```haproxy
backend app
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2 observe layer7 error-limit 10 on-error mark-down
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2 observe layer7 error-limit 10 on-error mark-down
```

With `observe layer7`, ten consecutive errors on real requests take the server out without waiting for the next probe. The `check` still decides when it comes back.

## Take it out yourself before deploying

To update a server, do not wait for the check to find it down. Drain it first:

```bash
echo "set server app/app1 state drain" | sudo socat stdio /run/haproxy/admin.sock
# deploy, verify and put it back
echo "set server app/app1 state ready" | sudo socat stdio /run/haproxy/admin.sock
```

In `drain` it stops getting new balanced traffic, but it finishes what it has and keeps serving whoever comes back with persistence. The commands need `socat` installed and a `stats socket` with `level admin` in the `global` section.

## When there are still errors, read the state in the log

With `option httplog` every request leaves a line, and the field that tells you most is the termination state, four characters saying who cut and in which phase. The first two are enough to get your bearings:

| State | What happened |
|---|---|
| `SC` | Could not connect to the server: refused or network |
| `sH` | The server did not send headers before `timeout server` |
| `SD` | The server cut off halfway through the response |
| `sQ` | The request expired while waiting in the queue |

The browser shows nearly the same thing for all of them, but the fix is nothing alike. `sH` is your application taking too long and `SD` is your application dying while it answers. And if `NOSRV` appears in place of a server, none was healthy: go back to the check and try it with `curl` from the balancer.

`sQ` only shows up if you set a per-server `maxconn`. Before raising it, measure how much concurrency the backend really takes, because queuing in HAProxy is visible and measurable, and drowning the server is not.

All of the above is checked against the documentation and has not been tested on a real balancer. Validate with `haproxy -c -f /etc/haproxy/haproxy.cfg` before every reload.

## Where to go next

If you do not have the basic setup yet, start with [HAProxy in front of two servers](haproxy_base.md). Persistence, TLS, rate limiting, reloads and the keepalived pair are in the [advanced page of the documentation](https://docs.frikiteam.es/en/doc/haproxy/haproxy_advanced/).
