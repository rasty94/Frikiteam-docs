---
title: "From a fresh k3s to your first website with valid HTTPS"
description: "What k3s ships with, how to add cert-manager, why you should try staging first and where to look when the certificate never arrives."
updated: 2026-12-26
---

You set up the cluster, deploy the application, open `http://192.168.1.50:31874` and it works. Then you want a domain name, the padlock and a second service on the same port 443, and you find that Kubernetes brings none of that. In the cloud the provider supplies it. In your rack you do.

k3s saves you a good part of the way, because it already comes with Traefik as the front door and ServiceLB to publish ports on the node itself. Certificates are what is missing.

Before you start you need a domain of your own and ports 80 and 443 on your router reaching the node. If you cannot open them, jump to the DNS part.

## The cluster

```bash
curl -sfL https://get.k3s.io | sh -
sudo k3s kubectl get nodes
```

That command runs a downloaded script as root, so read it first. Once you are past experimenting, pin the version with `INSTALL_K3S_VERSION` so the same recipe gives the same cluster.

To work from your own computer, copy `/etc/rancher/k3s/k3s.yaml`, replace `127.0.0.1` with the server's IP and point `KUBECONFIG` at the copy. That file gives full control of the cluster: treat it like a password.

With a single node there is no need to install MetalLB. [ServiceLB](https://docs.k3s.io/networking/networking-services) takes ports 80 and 443 on the machine and Traefik routes by name. MetalLB starts to make sense when you want separate IPs for several services or another node to take over.

## cert-manager

cert-manager requests certificates, stores them in a `Secret` and renews them. It is installed with Helm from its [OCI registry](https://cert-manager.io/docs/installation/helm/):

```bash
helm install cert-manager oci://quay.io/jetstack/charts/cert-manager \
  --version v1.22.0 \
  --namespace cert-manager --create-namespace \
  --set crds.enabled=true
kubectl get pods -n cert-manager
```

Then you have to tell it who signs. That is a `ClusterIssuer`, and it pays to create two. Start with the testing one:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-staging
spec:
  acme:
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    email: your-email@example.com
    privateKeySecretRef:
      name: letsencrypt-staging-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: traefik
```

The production one is the same, changing the name and the `Secret` to `letsencrypt-prod`, and the server to `https://acme-v02.api.letsencrypt.org/directory`.

The order matters because Let's Encrypt [limits how often you can ask](https://letsencrypt.org/docs/rate-limits/), and a broken configuration retrying in a loop can shut you out for days. Staging has far more headroom. No browser accepts its certificates, and that is exactly what you expect to see on the first try.

## Publishing

```bash
kubectl create deployment whoami --image=traefik/whoami --port=80
kubectl expose deployment whoami --port=80
```

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: whoami
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-staging
spec:
  ingressClassName: traefik
  tls:
    - hosts:
        - whoami.example.com
      secretName: whoami-tls
  rules:
    - host: whoami.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: whoami
                port:
                  number: 80
```

The annotation joins the two pieces. cert-manager sees it, reads the `tls` block, creates a `Certificate` and leaves the result in `whoami-tls`. When `kubectl get certificate` says `True`, change the annotation to `letsencrypt-prod`, apply and delete the `Secret` so the real one gets issued:

```bash
kubectl delete secret whoami-tls
```

If it does not load from home but does over mobile data, your router is not sending the traffic back inside. Solve it with an internal DNS that points that name at the node's IP.

## If the certificate never arrives

Issuance is a chain: `Certificate`, `CertificateRequest`, `Order` and `Challenge`. The reason is usually in the last link:

```bash
kubectl get certificate,certificaterequest,order,challenge -A
kubectl describe challenge -A
```

A connection error or a 404 almost always means Let's Encrypt cannot reach your port 80: DNS pointing elsewhere, no forwarding on the router or a provider that keeps you behind CGNAT. Retrying the issuance does not fix it and uses up your quota.

For those cases, or for a wildcard, or for services you never want open to the Internet, there is [DNS-01](https://cert-manager.io/docs/configuration/acme/dns01/). cert-manager creates a TXT record through your provider's API, with a token limited to that zone.

If you have seen guides using ingress-nginx, do not start there: the project [announced its retirement](https://www.kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) and since March 2026 it gets no security fixes.

The manifests have been checked against the documentation, with no test cluster behind them. And add the expiry date to some monitor, because Let's Encrypt no longer emails you.

## Where to go next

The [full page in the documentation](https://docs.frikiteam.es/en/doc/kubernetes/k3s_ingress_certmanager/) adds MetalLB, more nodes and the Cloudflare solver. To understand what you are requesting, see [TLS certificates](../networking/certificados_tls.md).
