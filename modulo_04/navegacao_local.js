// A lateral nativa é compartilhada. Cada núcleo guarda a sua abertura nesta página.
export default function({data, parentElement}) {
    if (!window.lceM04Lateral || window.lceM04Lateral.sessao !== data.sessao) {
        window.lceM04Lateral?.desmontar?.();
        window.lceM04Lateral = {sessao: data.sessao, locais: new Map()};
    }
    const estado = window.lceM04Lateral;
    const anterior = estado.ativo;
    estado.desmontar?.();
    const encerrarVisualizacao = prepararPosicaoVisualizacao(data);

    let local = estado.locais.get(data.ambiente);
    if (local?.epoca !== data.epoca) {
        local = {epoca: data.epoca, aberta: false, restaurando: true};
        estado.locais.set(data.ambiente, local);
    }
    if (anterior !== local) local.restaurando = true;
    estado.ativo = local;

    function sincronizar(aberta) {
        if (!local.restaurando) {
            local.aberta = aberta;
        } else if (aberta === local.aberta) {
            local.restaurando = false;
        } else {
            return local.aberta;
        }
    }

    const desmontar = observarLateralNativa(parentElement, sincronizar, () => {
        encerrarVisualizacao();
        estado.ativo = undefined;
        estado.desmontar = undefined;
    });
    if (estado.ativo === local) estado.desmontar = desmontar;
    return desmontar;
}
