---
title: "Your first Wazuh rule: less noise and an alert you will actually look at"
description: "How to raise the level of what matters, silence what does not and test each rule with wazuh-logtest before touching production. For Wazuh 4.14."
updated: 2026-12-26
---

You install Wazuh, roll out the agents and within a few days the dashboard is full of alerts nobody reads. The one that mattered, an SSH login from an address you do not know, is buried among notices about files that changed because you updated packages. It has warned me about intrusion attempts, and those are the ones you do not want to miss.

The factory rules are meant for any environment. To make them work in yours you have to tell it what deserves attention. We will do it with the easiest case to follow, SSH.

A warning first: this is for Wazuh 4.14. [Version 5.0 came out on 15 December 2026](https://documentation.wazuh.com/current/release-notes/release-5-0-0.html) and changes the analysis engine, the rules and the paths. It is not an in-place upgrade, so if you are on 4.14, stay here and read its [migration guide](https://documentation.wazuh.com/current/migration-guide/index.html) at your leisure.

## Where rules are written

The agent collects the logs and the manager decides. So rules always go on the manager, in one specific file: `/var/ossec/etc/rules/local_rules.xml`. The rule files shipped with the package are overwritten on upgrade. Yours take IDs from 100000 up so they do not clash with the official ones.

```xml
<group name="local,sshd,">
  <rule id="100010" level="10">
    <if_sid>5715</if_sid>
    <srcip>!192.168.0.0/16</srcip>
    <description>SSH: successful login from an external IP</description>
    <group>authentication_success,</group>
  </rule>

  <rule id="100011" level="12" frequency="5" timeframe="120">
    <if_matched_sid>5760</if_matched_sid>
    <same_source_ip />
    <description>SSH: possible brute force</description>
    <group>authentication_failures,</group>
  </rule>
</group>
```

The first rule detects nothing new. It starts from the [factory rule 5715](https://github.com/wazuh/wazuh/blob/v4.14.1/ruleset/rules/0095-sshd_rules.xml), a successful login, and raises its level when the address is not from your network. Replace `192.168.0.0/16` with yours.

The second one counts. If rule 5760, failed password, fires five times in two minutes from the same source, it produces a different, higher alert. Without `same_source_ip`, five typos by five different people would count as an attack.

## Which level interrupts someone

Every alert has a level and the manager uses two separate thresholds, in its `ossec.conf`:

```xml
<ossec_config>
  <alerts>
    <log_alert_level>3</log_alert_level>
    <email_alert_level>12</email_alert_level>
  </alerts>
</ossec_config>
```

The first decides what gets stored. The second, what sends you an email, if you have mail delivery configured. Storing is cheap; interrupting is not. If notices arrive every day and you do nothing with them, raise the threshold or fix the rule.

To quiet a specific alert, do not comment out the original rule. Create a child with `<if_sid>` pointing at the noisy one, give it `level="0"` and write in the description why you ignore it. It survives upgrades and in a year you will know what you were thinking.

## Test before restarting

Open `/var/ossec/bin/wazuh-logtest`, paste a real line from your `auth.log` and see what comes out: which decoder read it, which fields it extracted and which rule matched. Each session [loads the rules on its own](https://documentation.wazuh.com/4.14/user-manual/ruleset/testing.html), so you can test your change before it affects the running analysis.

If no fields show up, the problem is in the decoder. If they do but your rule does not fire, it is in the rule. To test the correlation, paste the failure line several times in the same session.

When it answers what you expect:

```bash
sudo systemctl restart wazuh-manager
```

A badly closed XML stops the manager from starting and leaves you without analysis, so do not skip the test.

## The missing alert

There is one gap none of these rules covers. An agent that stops reporting produces exactly the same as a quiet day: nothing. Run `/var/ossec/bin/agent_control -l` on the manager now and then or, better, create an alert for disconnected agents. It is the first place I would look if everything suddenly seemed very clean.

And if these two rules work for you, do not write twenty more in one go. Watch for a week which alerts repeat without you doing anything about them, and silence or raise them one at a time.

## To go further

Log collection, file monitoring, agent groups and retention are in the [full documentation page](https://docs.frikiteam.es/en/doc/monitoring/wazuh_logs/). What to do when the alert is real, in [Incident Response](../cybersecurity/respuesta_incidentes.md).

Run the rules through `wazuh-logtest` first.
