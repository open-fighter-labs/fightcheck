// Hash routes keep the current fighter, frame and local files alive while reading.
(() => {
  const guide = $('#handbook');
  const inspector = $('#inspector');
  const views = [...guide.querySelectorAll('[data-page]')];
  const links = [...guide.querySelectorAll('.title nav a')];
  const title = document.title;
  let inspectorScroll = 0;
  function navigate() {
    const tutorial = ['#tavi', '#genpaku', '#tutorials'].includes(location.hash);
    const route = tutorial ? '#tutorials' : location.hash;
    const page = views.find((view) => route === '#' + view.dataset.page);
    guide.querySelector('h1').textContent = tutorial ? 'Community tutorials' : 'How to use FightCheck';
    $('#tutorialLink').hidden = Boolean(page);
    showLesson(tutorial ? location.hash : null);
    const leaving = !guide.hidden && !page;
    if (page && !inspector.hidden) inspectorScroll = window.scrollY;
    inspector.hidden = $('#helpLink').hidden = Boolean(page);
    guide.hidden = $('#returnLink').hidden = !page;
    document.title = tutorial
      ? (location.hash === '#genpaku' ? 'Genpaku' : 'Tavi') + ' · FightCheck tutorials'
      : page
        ? page.getAttribute('aria-label') + ' · FightCheck'
        : title;
    for (const view of views) view.hidden = view !== page;
    for (const link of links) {
      if (link.hash === route) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    $('#copyStatus').textContent = '';
    if (page) {
      guide.querySelector('h1').focus({ preventScroll: true });
      window.scrollTo(0, 0);
    } else if (leaving) {
      scale();
      $('#helpLink').focus({ preventScroll: true });
      window.scrollTo(0, inspectorScroll);
    }
  }
  window.addEventListener('hashchange', navigate);
  navigate();

  const platforms = guide.querySelectorAll('[data-runner]');
  function platform(runner) {
    for (const control of platforms) pressed(control, control.dataset.runner === runner);
    for (const code of guide.querySelectorAll('[data-page="cli"] .snippet code')) {
      code.textContent = code.textContent.replace(/^(python3|py) /, runner + ' ');
    }
  }
  for (const control of platforms) control.onclick = () => platform(control.dataset.runner);
  if (/Windows/i.test(navigator.userAgent)) platform('py');

  for (const box of guide.querySelectorAll('.snippet')) {
    const code = box.querySelector('code');
    if (box.classList.contains('prose')) code.textContent = code.textContent.trim().replace(/\s+/g, ' ');
    const copy = button('Copy', async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        copy.textContent = 'Copied';
        $('#copyStatus').textContent = 'Copied to clipboard.';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copy.textContent = 'Selected';
        $('#copyStatus').textContent = 'Text selected. Use your device’s copy command.';
      }
      setTimeout(() => (copy.textContent = 'Copy'), 1800);
    });
    copy.setAttribute(
      'aria-label',
      'Copy ' +
        (box.classList.contains('prose') ? 'review prompt' : code.textContent.split('fightcheck ')[1]),
    );
    box.append(copy);
  }
})();
