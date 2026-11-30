
/*
  SIMULAÇÃO DO BANCO DE DADOS

  Em uma aplicação real, estes dados poderiam vir de uma API,
  por exemplo:

  fetch("/api/alunos")
    .then(response => response.json())
    .then(data => renderStudents(data));
*/

const alunos = [
  { nome: "Carlos", sobrenome: "Eduardo", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345112011", email: "emailexemple@escolar.ifrn.edu.br", turma: "informatica 2022", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Selene", sobrenome: "Mendes", startDate: "01/09/2026", endDate: "22/09/2026", situacao: "Pendente", matricula: "2021345112021", email: "emailexemple@escolar.ifrn.edu.br", turma: "informatica 2022", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Matheus", sobrenome: "Nascimento", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345112101", email: "emailexemple@escolar.ifrn.edu.br", turma: "logistica 2022", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Ana Maria", sobrenome: "Maria", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345112041", email: "emailexemple@escolar.ifrn.edu.br", turma: "informatica 2024", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Gerferson", sobrenome: "Evertom", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345212301", email: "emailexemple@escolar.ifrn.edu.br", turma: "edificações 2025", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Clara", sobrenome: "Eduardo", startDate: "22/09/2026", endDate: "22/09/2026", situacao: "Pendente", matricula: "2021345112021", email: "emailexemple@escolar.ifrn.edu.br", turma: "edificações 2024", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Luiz", sobrenome: "Felipe", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345112501", email: "emailexemple@escolar.ifrn.edu.br", turma: "informatica 2024", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" },
  { nome: "Romário", sobrenome: "Lopes", startDate: "22/09/2026", endDate: "22/10/2026", situacao: "Normal", matricula: "2021345112012", email: "emailexemple@escolar.ifrn.edu.br", turma: "logistica 2022", turno: "matutino", livro: "Livro Exemple", codigo_livro: "dsds$#%bhv$%¨@¨hGgdd" }
];

const studentsList = document.getElementById("studentsList");
const searchInput = document.getElementById("searchInput");

/*
  Renderiza os alunos na tela.
*/
function renderStudents(lista) {
  studentsList.innerHTML = "";

  if (lista.length === 0) {
    studentsList.innerHTML = `
          <div class="empty-state">
            Nenhum aluno encontrado.
          </div>
        `;
    return;
  }

  lista.forEach(aluno => {
    const row = document.createElement("div");
    row.classList.add("student-row");

    const statusClass =
      aluno.situacao.toLowerCase() === "pendente"
        ? "pendente"
        : "normal";

    row.innerHTML = `
          <div>${aluno.nome}</div>
          <div>${aluno.startDate}</div>
          <div>${aluno.endDate}</div>
          <div>
            <span class="status ${statusClass}">
              ${aluno.situacao}
            </span>
          </div>
          <div>${aluno.matricula}</div>
          <div>
            <button
              class="inspection-btn"
              type="button"
              data-index="${alunos.indexOf(aluno)}"
              aria-label="Inspecionar ${aluno.nome} ${aluno.sobrenome}"
            >
              Inspecionar
            </button>
          </div>
        `;

    studentsList.appendChild(row);
  });

}

/* ========================= MODAL ========================= */
const modalOverlay = document.getElementById("studentModalOverlay");
const closeModalButton = document.getElementById("closeModal");
let selectedInspectionButton = null;

function abrirModal(aluno, button) {
  if (!modalOverlay || !closeModalButton) return;

  selectedInspectionButton = button;
  document.getElementById("modalFullName").textContent = `${aluno.nome} ${aluno.sobrenome}`;
  document.getElementById("modalEmail").textContent = aluno.email;
  document.getElementById("modalTurma").textContent = aluno.turma;
  document.getElementById("modalTurno").textContent = aluno.turno;
  document.getElementById("modalMatricula").textContent = aluno.matricula;
  document.getElementById("modalLivro").textContent = aluno.livro;
  document.getElementById("modalCodigoLivro").textContent = aluno.codigo_livro;
  document.getElementById("modalDevolucao").textContent = aluno.endDate;
  document.getElementById("modalRetirada").textContent = aluno.startDate;

  const status = document.getElementById("modalStatus");
  const pendente = aluno.situacao.toLowerCase() === "pendente";
  status.textContent = pendente ? "Pendente" : "No Prazo";
  status.style.background = pendente ? "#ff3b45" : "#00d928";

  modalOverlay.classList.add("show");
  modalOverlay.setAttribute("aria-hidden", "false");
  document.body.style.overflow = "hidden";
  closeModalButton.focus();
}

function fecharModal() {
  if (!modalOverlay) return;

  modalOverlay.classList.remove("show");
  modalOverlay.setAttribute("aria-hidden", "true");
  document.body.style.overflow = "";
  if (selectedInspectionButton) {
    selectedInspectionButton.classList.remove("selected", "clicked");
    selectedInspectionButton = null;
  }
}

if (closeModalButton) {
  closeModalButton.addEventListener("click", fecharModal);
}

if (modalOverlay) {
  modalOverlay.addEventListener("click", event => {
    if (event.target === modalOverlay) fecharModal();
  });
}

document.addEventListener("keydown", event => {
  if (event.key === "Escape" && modalOverlay?.classList.contains("show")) fecharModal();
});

document.getElementById("suapButton")?.addEventListener("click", () => {
  window.open("https://suap.ifrn.edu.br/", "_blank", "noopener,noreferrer");
});

document.getElementById("standardReminder")?.addEventListener("click", () => {
  window.open("about:blank", "_blank");
});

document.getElementById("customEmail")?.addEventListener("click", () => {
  window.open("about:blank", "_blank");
});

studentsList.addEventListener("click", event => {
  const button = event.target.closest(".inspection-btn");
  if (!button) return;

  const aluno = alunos[Number(button.dataset.index)];
  if (!aluno) return;

  document.querySelectorAll(".inspection-btn").forEach(item => {
    item.classList.remove("selected", "clicked");
  });

  void button.offsetWidth;
  button.classList.add("clicked", "selected");
  abrirModal(aluno, button);
});

/*
  FILTRO POR NOME OU MATRÍCULA

  A tabela é atualizada enquanto o professor digita.
*/
searchInput.addEventListener("input", () => {
  const termo = searchInput.value
    .trim()
    .toLowerCase();

  const alunosFiltrados = alunos.filter(aluno =>
    aluno.nome.toLowerCase().includes(termo) ||
    aluno.matricula.toLowerCase().includes(termo)
  );

  renderStudents(alunosFiltrados);
});

/*
  NAVBAR

  Apenas troca visualmente o item ativo.
  A navegação real poderá ser implementada depois.
*/
document.querySelectorAll(".nav-item").forEach(item => {
  item.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach(nav => {
      nav.classList.remove("active");
    });

    item.classList.add("active");
  });
});

// Primeira renderização
renderStudents(alunos);