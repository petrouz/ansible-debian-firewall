(() => {
  const target = document.getElementById('playbook-console');
  if (!target) return;

  const header = [
    ['cmd', '$ ansible-playbook -i inventories/example/hosts.yml site.yml --diff'],
    ['play', 'PLAY [Deploy Debian firewalls]'],
    ['task', 'TASK [Gathering Facts]'],
    ['ok', 'ok: [fw1]'],
    ['ok', 'ok: [fw2]'],
  ];

  const blocks = [
    { tag: 'base', task: 'base : Install base packages', lines: [['changed', 'changed: [fw1] => chrony, rsyslog, unattended-upgrades'], ['changed', 'changed: [fw2] => chrony, rsyslog, unattended-upgrades']] },
    { tag: 'base', task: 'base : Configure SSH hardening', lines: [['changed', 'changed: [fw1] => sshd_config.d/00-base-hardening.conf'], ['changed', 'changed: [fw2] => sshd_config.d/00-base-hardening.conf']] },
    { tag: 'network', task: 'network : Configure network interfaces', lines: [['changed', 'changed: [fw1] => 10-eth0.network, 10-eth1.network'], ['changed', 'changed: [fw2] => 10-eth0.network, 10-eth1.network']] },
    { tag: 'network', task: 'network : Apply systemd-networkd configuration', lines: [['ok', 'ok: [fw1] => interfaces up, addresses present'], ['ok', 'ok: [fw2] => interfaces up, addresses present']] },
    { tag: 'nftables', task: 'nftables : Validate and load ruleset', lines: [['changed', 'changed: [fw1] => nft -c ok, 214 rules'], ['changed', 'changed: [fw2] => nft -c ok, 214 rules']] },
    { tag: 'wireguard', task: 'wireguard : Write interface and peer configuration', lines: [['changed', 'changed: [fw1] => wg0 peers=4'], ['changed', 'changed: [fw2] => wg0 peers=4']] },
    { tag: 'strongswan', task: 'strongswan : Deploy IPsec configuration', lines: [['changed', 'changed: [fw1] => 2 tunnels'], ['changed', 'changed: [fw2] => 2 tunnels']] },
    { tag: 'frr', task: 'frr : Reload FRR configuration', lines: [['changed', 'changed: [fw1] => frr-reload.py --reload'], ['changed', 'changed: [fw2] => frr-reload.py --reload']] },
    { tag: 'conntrackd', task: 'conntrackd : Synchronize connection states', lines: [['ok', 'ok: [fw1] => synchronized'], ['ok', 'ok: [fw2] => synchronized']] },
    { tag: 'keepalived', task: 'keepalived : Configure VRRP failover', lines: [['ok', 'ok: [fw1] => state=MASTER'], ['ok', 'ok: [fw2] => state=BACKUP']] },
  ];

  const recap = [
    ['play', 'PLAY RECAP'],
    ['changed', 'fw1 : ok=58 changed=12 unreachable=0 failed=0'],
    ['changed', 'fw2 : ok=57 changed=9 unreachable=0 failed=0'],
  ];

  const colors = {
    cmd: 'text-slate-300',
    play: 'text-cyan-300',
    task: 'text-cyan-300',
    ok: 'text-emerald-300',
    changed: 'text-yellow-300',
  };

  const escape = (value) => value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

  let timer = null;
  let filter = 'all';

  const build = () => {
    const lines = [...header];
    blocks.forEach((block) => {
      if (filter !== 'all' && block.tag !== filter) return;
      lines.push(['', '']);
      lines.push(['task', `TASK [${block.task}]`]);
      block.lines.forEach((line) => lines.push(line));
    });
    lines.push(['', '']);
    lines.push(...recap);
    return lines;
  };

  const render = () => {
    if (timer) window.clearTimeout(timer);
    const lines = build();
    const output = [];
    let index = 0;
    target.innerHTML = '';

    const step = () => {
      if (index >= lines.length) return;
      const [kind, text] = lines[index];
      output.push(`<span class="${colors[kind] || 'text-slate-300'}">${escape(text)}</span>`);
      target.innerHTML = output.join('\n');
      target.scrollTop = target.scrollHeight;
      index += 1;
      if (index < lines.length) timer = window.setTimeout(step, 220);
    };

    step();
  };

  document.querySelectorAll('[data-console-tag]').forEach((button) => {
    button.addEventListener('click', () => {
      filter = button.dataset.consoleTag;
      document.querySelectorAll('[data-console-tag]').forEach((item) => {
        item.classList.toggle('is-active', item === button);
      });
      render();
    });
  });

  render();
})();
