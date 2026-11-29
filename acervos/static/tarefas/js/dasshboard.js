 /*
      SIMULAÇÃO DO BANCO DE DADOS

      Em uma aplicação real, estes dados poderiam vir de uma API,
      por exemplo:

      fetch("/api/alunos")
        .then(response => response.json())
        .then(data => renderStudents(data));
    */

    const alunos = [
      {
        nome: "Carlos",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345112011"
      },
      {
        nome: "Selene",
        startDate: "01/09/2026",
        endDate: "22/09/2026",
        situacao: "Pendente",
        matricula: "2021345112021"
      },
      {
        nome: "Matheus",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345112101"
      },
      {
        nome: "Ana",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345112041"
      },
      {
        nome: "Gerferson",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345212301"
      },
      {
        nome: "Clara",
        startDate: "22/09/2026",
        endDate: "22/09/2026",
        situacao: "Pendente",
        matricula: "2021345112021"
      },
      {
        nome: "Luiz",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345112501"
      },
      {
        nome: "Romário",
        startDate: "22/09/2026",
        endDate: "22/10/2026",
        situacao: "Normal",
        matricula: "2021345112012"
      }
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
              data-matricula="${aluno.matricula}"
            >
              Inspeção
            </button>
          </div>
        `;

        studentsList.appendChild(row);
      });

      /*
        Os botões são criados dinamicamente junto com as linhas.
        Por enquanto não existe ação para eles.
      */
      document.querySelectorAll(".inspection-btn").forEach(button => {
        button.addEventListener("click", () => {
          console.log(
            "Botão Inspeção clicado. Matrícula:",
            button.dataset.matricula
          );

          // Futuramente:
          // window.location.href = "aluno.html?id=" + button.dataset.matricula;
        });
      });
    }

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