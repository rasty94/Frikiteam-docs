---
title: "Docker images that stay small and don't rebuild everything over one line"
description: "Split build and runtime, order the Dockerfile so the cache works and leave out what you don't need, with a Go service as the example."
updated: 2026-12-26
---

You change one line of code, run `docker build` and it downloads every dependency again. When it finishes, the image is far bigger than your program, because it carries the compiler, the headers and half a distribution that were only needed for a few seconds.

Both problems come from a `Dockerfile` like this one:

```dockerfile
FROM golang:1.27-alpine
WORKDIR /app
COPY . .
RUN go build -o app
CMD ["./app"]
```

It works, and that is why it stays that way. The example is in Go, but the fix applies to any language that compiles or installs dependencies.

Before touching anything, look at where you start:

```bash
docker image ls miapp
docker history miapp
```

The first gives the total size and the second, what each layer adds. Keep the number to compare.

## Compile in one image, run in another

A `Dockerfile` can have several `FROM` lines. Each one starts a stage, and the final image keeps only the last one plus whatever you explicitly copy from the earlier ones. This is called a [multi-stage build](https://docs.docker.com/build/building/multi-stage/).

```dockerfile
# Build stage
FROM golang:1.27-alpine AS build
WORKDIR /src
COPY go.* ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /out/app

# Runtime stage
FROM alpine:3.25
RUN apk add --no-cache ca-certificates && adduser -D -u 1000 appuser
COPY --from=build /out/app /usr/local/bin/app
USER appuser
ENTRYPOINT ["app"]
```

The compiler and the source code stay in the first stage. A binary moves on to the second. `CGO_ENABLED=0` means it doesn't depend on the system's C libraries, which is what lets you move it without surprises. And while you are rewriting the end, `USER` keeps it from running as root.

## Order decides what gets repeated

Notice that `go.mod` and `go.sum` are copied before the rest of the code. Docker reuses each layer as long as nothing that produces it changes, and as soon as one does, it redoes all the ones below.

With `COPY . .` at the top, any edit invalidates the dependency download. Copying the files that declare them first means the download only repeats when they change. The general rule is to put what rarely changes at the top and what you touch daily at the bottom.

The same logic explains a classic failure in Debian or Ubuntu images. If `apt-get update` is in one `RUN` and `apt-get install` in another, the package index stays cached and one day you try to install versions that no longer exist. They go together, with the cleanup in the same instruction, because deleting in a later layer doesn't make the earlier one any lighter:

```dockerfile
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
```

## What shouldn't get in

`COPY . .` copies everything in the directory: the Git history, the binaries you built by hand and, with bad luck, the `.env` with the passwords. A `.dockerignore` file next to the `Dockerfile` prevents it:

```text
.git
.env
*.log
bin/
```

With several stages, whatever stays in the build stage never reaches the final image, but it does reach the cache of the machine that builds. Secrets don't get copied into any stage.

## If it is still slow

When `go.mod` changes, the dependency layer downloads everything again. BuildKit lets you mount a [cache that persists between builds](https://docs.docker.com/build/cache/optimize/) without becoming part of the image. Replace the two `RUN` instructions of the first stage with these:

```dockerfile
RUN --mount=type=cache,target=/go/pkg/mod go mod download
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 go build -o /out/app
```

Bear in mind that this cache lives on the machine. On a CI runner that starts empty every time you will find nothing in it.

## How far to push it

For the final stage, Alpine is a good starting point: it is small and has a shell to look around when something fails. If your program needs glibc, use Debian slim, because Alpine ships musl and that is where odd errors show up. [Distroless](https://github.com/GoogleContainerTools/distroless) images also remove the shell and the package manager; I would pick them once you know how to debug without getting into the container.

Run `docker image ls` again and compare. And rebuild now and then with `docker build --pull`, or you will stay on the base image you downloaded the first time.

Not built on a machine: the snippets were checked against the Docker documentation.

## Where to go next

A small image is not a locked-down container: the next step is [running it with just the permissions it needs](docker_security.md). The rest of the advice, including volumes and configuration, is in the [optimization page of the documentation](https://docs.frikiteam.es/en/doc/docker/docker_optimizations/).
