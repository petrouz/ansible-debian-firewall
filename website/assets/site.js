(() => {
  const root = document.documentElement;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const themeButtons = [...document.querySelectorAll('#theme-toggle, #theme-toggle-mobile')];
  const applyTheme = (theme) => {
    root.dataset.theme = theme;
    themeButtons.forEach((button) => {
      button.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
      button.textContent = theme === 'dark' ? 'Light' : 'Dark';
    });
  };

  let theme = localStorage.getItem('adf-theme');
  if (!theme) {
    theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  applyTheme(theme);

  themeButtons.forEach((button) => {
    button.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      localStorage.setItem('adf-theme', next);
      applyTheme(next);
    });
  });

  const progress = document.getElementById('progress');
  if (progress) {
    const update = () => {
      const height = document.documentElement.scrollHeight - window.innerHeight;
      progress.style.width = height > 0 ? `${(window.scrollY / height) * 100}%` : '0%';
    };
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
  }

  document.querySelectorAll('pre').forEach((pre) => {
    if (pre.closest('.no-copy')) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'copy-btn';
    button.textContent = 'Copy';
    button.addEventListener('click', async () => {
      const code = pre.querySelector('code');
      const text = (code || pre).innerText;
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = 'Copied';
      } catch (error) {
        button.textContent = 'Failed';
      }
      window.setTimeout(() => { button.textContent = 'Copy'; }, 1500);
    });
    pre.appendChild(button);
  });

  const reveal = document.querySelectorAll('.reveal');
  if (reduced || !('IntersectionObserver' in window)) {
    reveal.forEach((element) => element.classList.add('is-visible'));
  } else {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -10% 0px' });
    reveal.forEach((element) => observer.observe(element));
  }

  const tocLinks = [...document.querySelectorAll('[data-toc]')];
  const sections = tocLinks
    .map((link) => document.querySelector(link.getAttribute('href')))
    .filter(Boolean);
  if (sections.length && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        tocLinks.forEach((link) => {
          link.classList.toggle('is-active', link.getAttribute('href') === `#${entry.target.id}`);
        });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach((section) => observer.observe(section));
  }

  const tabs = [...document.querySelectorAll('[data-role-tab]')];
  const panels = [...document.querySelectorAll('[data-role-panel]')];
  tabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      const role = tab.dataset.roleTab;
      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle('is-active', active);
        item.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      panels.forEach((panel) => {
        panel.hidden = panel.dataset.rolePanel !== role;
      });
    });
  });

  const failover = document.getElementById('ha-failover');
  if (failover) {
    const nodes = [...document.querySelectorAll('.ha-node')];
    const log = document.getElementById('ha-log');
    const messages = [
      'fw1 stops answering VRRP advertisements',
      'fw2 misses three adverts and takes the MASTER state',
      'the VIP moves to fw2 and gratuitous ARP updates the network',
      'conntrackd replays the synchronized connection table on fw2',
    ];
    let step = 0;
    failover.addEventListener('click', () => {
      step = (step + 1) % (messages.length + 1);
      if (step === 0) {
        nodes.forEach((node, index) => {
          node.dataset.state = index === 0 ? 'MASTER' : 'BACKUP';
        });
        if (log) log.textContent = 'Both nodes are healthy. fw1 is MASTER.';
        failover.textContent = 'Kill the MASTER';
        return;
      }
      nodes.forEach((node, index) => {
        node.dataset.state = index === 0 ? 'FAULT' : 'MASTER';
      });
      if (log) log.textContent = messages[step - 1];
      failover.textContent = step === messages.length ? 'Restore fw1' : 'Next step';
    });
  }

  const search = document.getElementById('var-search');
  const roleSelect = document.getElementById('var-role');
  const table = document.getElementById('var-table');
  const count = document.getElementById('var-count');
  if (search && roleSelect && table) {
    let data = {};
    let rows = [];

    const render = () => {
      const query = search.value.trim().toLowerCase();
      const role = roleSelect.value;
      const visible = rows.filter((row) => {
        if (role !== 'all' && row.role !== role) return false;
        if (!query) return true;
        return `${row.name} ${row.description} ${row.default}`.toLowerCase().includes(query);
      });
      table.querySelector('tbody').innerHTML = visible.map((row) => `
        <tr>
          <td class="px-4 py-2 font-mono text-xs text-red-600">${row.name}</td>
          <td class="px-4 py-2 text-xs">${row.role}</td>
          <td class="px-4 py-2 text-xs">${row.type}</td>
          <td class="px-4 py-2 text-xs font-mono">${row.default || 'empty'}</td>
          <td class="px-4 py-2 text-xs">${row.description}</td>
        </tr>`).join('');
      if (count) count.textContent = `${visible.length} variables`;
    };

    fetch('data/roles.json')
      .then((response) => response.json())
      .then((json) => {
        data = json;
        rows = Object.entries(data).flatMap(([role, value]) =>
          (value.options || []).map((option) => ({ role, ...option }))
        );
        roleSelect.innerHTML = '<option value="all">All roles</option>' +
          Object.keys(data).map((role) => `<option value="${role}">${role}</option>`).join('');
        render();
      })
      .catch(() => {
        if (count) count.textContent = 'Variable index unavailable';
      });

    search.addEventListener('input', render);
    roleSelect.addEventListener('change', render);

    document.addEventListener('keydown', (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        search.focus();
        search.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'center' });
      }
    });
  }
})();
