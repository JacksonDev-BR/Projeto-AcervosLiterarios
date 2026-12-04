(() => {
  const dataElement = document.getElementById('dashboard-data');
  const loans = dataElement ? JSON.parse(dataElement.textContent) : [];
  const rows = [...document.querySelectorAll('#studentRows tr[data-loan-id]')];
  const search = document.getElementById('search');
  const statusFilter = document.getElementById('statusFilter');
  const bookFilter = document.getElementById('bookFilter');
  const resultCount = document.getElementById('resultCount');
  const toastElement = document.getElementById('toast');
  const overlay = document.getElementById('overlay');
  const closeButton = document.getElementById('close');
  const modalById = new Map(loans.map(loan => [String(loan.id), loan]));
  let selectedLoan = null;
  let previousFocus = null;
  let toastTimer;

  function showToast(message) {
    toastElement.textContent = message;
    toastElement.classList.add('show');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toastElement.classList.remove('show'), 2800);
  }

  function initializeBookFilter() {
    const titles = [...new Set(loans.map(loan => loan.livro))].sort((a, b) => a.localeCompare(b, 'pt-BR'));
    titles.forEach(title => {
      const option = document.createElement('option');
      option.value = title.toLocaleLowerCase('pt-BR');
      option.textContent = title;
      bookFilter.append(option);
    });
  }

  function applyFilters() {
    const term = search.value.trim().toLocaleLowerCase('pt-BR');
    const status = statusFilter.value;
    const book = bookFilter.value;
    let visible = 0;

    rows.forEach(row => {
      const matches = row.dataset.search.toLocaleLowerCase('pt-BR').includes(term)
        && (!status || row.dataset.status === status)
        && (!book || row.dataset.book === book);
      row.hidden = !matches;
      if (matches) visible += 1;
    });

    const emptyRow = document.getElementById('filteredEmptyRow');
    if (visible === 0 && rows.length > 0) {
      if (!emptyRow) {
        const tr = document.createElement('tr');
        tr.id = 'filteredEmptyRow';
        tr.innerHTML = '<td colspan="6" class="filtered-empty">Nenhum empréstimo corresponde aos filtros.</td>';
        document.getElementById('studentRows').append(tr);
      }
    } else if (emptyRow) {
      emptyRow.remove();
    }

    resultCount.textContent = `${visible} de ${rows.length} empréstimos ativos`;
  }

  function badgeClass(status) {
    return status || '';
  }

  function openModal(loan, trigger) {
    if (!loan) return;
    selectedLoan = loan;
    previousFocus = trigger;
    document.getElementById('mInitial').textContent = loan.nome.split(/\s+/).slice(0, 2).map(name => name[0]).join('').toLocaleUpperCase('pt-BR');
    document.getElementById('mName').textContent = loan.nome;
    document.getElementById('mRegistration').textContent = `Matrícula ${loan.matricula}`;
    document.getElementById('mEmail').textContent = loan.email || 'E-mail não informado';
    document.getElementById('mBook').textContent = loan.livro;
    document.getElementById('mCode').textContent = loan.codigo;
    document.getElementById('mStart').textContent = loan.retirada;
    document.getElementById('mEnd').textContent = loan.devolucao;

    const status = document.getElementById('mStatus');
    status.className = `pill ${badgeClass(loan.status_css)}`;
    status.textContent = loan.status;

    const subject = encodeURIComponent('Lembrete de devolução de livro - IFRN');
    const body = encodeURIComponent(`Olá, ${loan.nome}. Lembramos que a devolução de "${loan.livro}" está prevista para ${loan.devolucao}.`);
    const mailto = loan.email ? `mailto:${loan.email}?subject=${subject}&body=${body}` : '';
    document.getElementById('reminder').href = mailto;
    document.getElementById('email').href = loan.email
      ? `mailto:${loan.email}?subject=${encodeURIComponent('Contato da biblioteca - IFRN')}`
      : '';
    document.getElementById('reminder').setAttribute('aria-disabled', String(!loan.email));
    document.getElementById('email').setAttribute('aria-disabled', String(!loan.email));

    overlay.classList.add('show');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    closeButton.focus();
  }

  function closeModal() {
    overlay.classList.remove('show');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    selectedLoan = null;
    if (previousFocus) previousFocus.focus();
  }

  function exportCsv() {
    const visibleLoans = rows
      .filter(row => !row.hidden)
      .map(row => modalById.get(row.dataset.loanId))
      .filter(Boolean);
    const columns = ['Estudante', 'Matrícula', 'E-mail institucional', 'Livro', 'Identificador do exemplar', 'Retirada', 'Devolução prevista', 'Situação'];
    const values = visibleLoans.map(loan => [loan.nome, loan.matricula, loan.email, loan.livro, loan.codigo, loan.retirada, loan.devolucao, loan.status]);
    const csv = '\uFEFF' + [columns, ...values]
      .map(line => line.map(value => `"${String(value ?? '').replaceAll('"', '""')}"`).join(';'))
      .join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'emprestimos_pnld.csv';
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    showToast(`${visibleLoans.length} registro(s) exportado(s).`);
  }

  initializeBookFilter();
  search.addEventListener('input', applyFilters);
  statusFilter.addEventListener('change', applyFilters);
  bookFilter.addEventListener('change', applyFilters);
  document.getElementById('exportBtn').addEventListener('click', exportCsv);

  document.getElementById('studentRows').addEventListener('click', event => {
    const trigger = event.target.closest('[data-open-loan]');
    if (!trigger) return;
    openModal(modalById.get(trigger.dataset.openLoan), trigger);
  });

  closeButton.addEventListener('click', closeModal);
  overlay.addEventListener('click', event => {
    if (event.target === overlay) closeModal();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && overlay.classList.contains('show')) closeModal();
  });

  const showLateButton = document.getElementById('showLate');
  if (showLateButton) {
    showLateButton.addEventListener('click', () => {
      statusFilter.value = 'atrasado';
      applyFilters();
      showToast('Filtro de empréstimos em atraso aplicado.');
    });
  }

  document.getElementById('reminder').addEventListener('click', event => {
    if (!selectedLoan || !selectedLoan.email) {
      event.preventDefault();
      showToast('Este aluno não possui e-mail institucional cadastrado.');
    }
  });
  document.getElementById('email').addEventListener('click', event => {
    if (!selectedLoan || !selectedLoan.email) {
      event.preventDefault();
      showToast('Este aluno não possui e-mail institucional cadastrado.');
    }
  });
})();
