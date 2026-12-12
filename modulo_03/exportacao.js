// Aciona o mesmo download PNG da barra Plotly do ambiente ativo.
export default function({parentElement, data}) {
    const baixar = parentElement.querySelector(".lce-m03-baixar");
    const status = parentElement.querySelector("[role=status]");
    baixar.onclick = () => {
        const componente = document.querySelector(".st-key-" + data.prefixo + "graph");
        const comando = componente?.querySelector(
            '[data-title="Download plot as a PNG"], [aria-label="Download plot as a PNG"]');
        if (comando) {
            comando.click();
            status.textContent = "Download solicitado. Consulte os downloads do navegador.";
        } else {
            status.textContent = "Aguarde o gráfico terminar de carregar e tente novamente.";
        }
    };
}
