const Root = document.documentElement;
const btn = document.getElementById("btnTrocaDeTema");
const arquivo1 = document.getElementById("arquivo1");
const arquivo2 = document.getElementById("arquivo2");
const formulario = document.getElementById("formulario");
const alertaError = document.getElementById("alertaErro");
const mensagemErro = document.getElementById("mensagemErro");
const alertaSucesso = document.getElementById("alertaSucesso");
const mensagemSucesso = document.getElementById("mensagemSucesso");
const removerArquivo1 = document.getElementById("removerArquivo1");
const removerArquivo2 = document.getElementById("removerArquivo2");
const btnPrimario = document.getElementById("btnPrimario");
const temaSalvo = localStorage.getItem("tema");
const API_URL = "/merge";

function mostrarErro(mensagem) {
  alertaSucesso.classList.remove("visivel");
  mensagemErro.textContent = mensagem;
  alertaError.classList.add("visivel");

  setTimeout(() => {
    alertaError.classList.remove("visivel");
  }, 5000);
}

function mostrarSucesso(mensagem) {
  alertaError.classList.remove("visivel");
  mensagemSucesso.textContent = mensagem;
  alertaSucesso.classList.add("visivel");
}

removerArquivo1.addEventListener("click", () => {
  arquivo1.value = "";
});

removerArquivo2.addEventListener("click", () => {
  arquivo2.value = "";
});

// Botão para a troca de tema
btn.addEventListener("click", () => {
  const escuro = Root.getAttribute("data-tema") === "escuro";
  if (escuro) {
    Root.removeAttribute("data-tema");
    localStorage.setItem("tema", "claro");
  } else {
    Root.setAttribute("data-tema", "escuro");
    localStorage.setItem("tema", "escuro");
  }
});

// Mantendo o tema salvo no localStorage
if (temaSalvo === "escuro") {
  Root.setAttribute("data-tema", "escuro");
}

// Validando campos
function validarDados() {
  if (!arquivo1.files.length || !arquivo2.files.length) {
    mostrarErro("Selecione os dois arquivos!");
    return false;
  }
  return true;
}

// Fetch
async function enviarDados(formData) {
  btnPrimario.textContent = "Processando...";
  btnPrimario.disabled = true;

  try {
    const res = await fetch(API_URL, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      // Se o servidor caiu (502/504), a resposta não é JSON
      let msg = "O servidor demorou demais ou ficou sem memória. Tente um arquivo menor.";
      try {
        const erro = await res.json();
        msg = erro.erro || msg;
      } catch (_) {}
      mostrarErro(msg);
      return;
    }

    // Relatório da validação
    const rel = JSON.parse(res.headers.get("X-Relatorio") || "{}");
    if (rel.total !== undefined) {
      let texto = `${rel.encontrados} de ${rel.total} itens encontrados`;
      if (rel.nao_encontrados > 0) texto += ` | ${rel.nao_encontrados} sem correspondência`;
      if (rel.duplicados_removidos > 0) texto += ` | ${rel.duplicados_removidos} duplicados ignorados no secundário`;
      mostrarSucesso(texto);
    }

    // Pegando a resposta que veio do Flask
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = url;
    link.download = "DataMerge.xlsx";
    document.body.appendChild(link);
    link.click();
    link.remove();

    // Espera um pouco antes de liberar a URL, senão o download pode falhar
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  } catch (error) {
    mostrarErro("Não foi possível conectar ao servidor!");
  } finally {
    btnPrimario.textContent = "Baixar";
    btnPrimario.disabled = false;
  }
}

// Enviando para o BackEnd
formulario.addEventListener("submit", (e) => {
  e.preventDefault();

  if (!validarDados()) {
    return;
  }

  const formData = new FormData(formulario);
  enviarDados(formData);
});
