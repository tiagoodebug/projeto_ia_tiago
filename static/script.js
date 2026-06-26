function toggleLateral() {
    document.getElementById('menu_lateral').classList.toggle('fechado');
}

function mudarPainel(id, el) {
    document.querySelectorAll('.aba').forEach(a => a.classList.add('escondida'));
    document.getElementById(`painel-${id}`).classList.remove('escondida');
    document.querySelectorAll('.item_nav').forEach(i => i.classList.remove('ativa'));
    el.classList.add('ativa');
}

async function comandoIA(ordem) {
    const video = document.getElementById('player');
    const sinal = document.getElementById('sinal');
    
    await fetch(`/ia/${ordem}`, { method: 'POST' });
    
    if (ordem === 'ligar') {
        video.src = `/stream?t=${Date.now()}`;
        sinal.innerText = 'Ativo';
        sinal.className = 'tag on';
    } else {
        video.src = '';
        sinal.innerText = 'Desligado';
        sinal.className = 'tag off';
    }
}

async function enviarConfig() {
    const c = document.getElementById('f_conf').value;
    const p = document.getElementById('f_pac').value;
    
    document.getElementById('val_conf').innerText = parseFloat(c).toFixed(2);
    document.getElementById('val_pac').innerText = p;
    
    await fetch(`/config/ajustar?conf=${c}&paciencia=${p}`, { method: 'POST' });
}

async function limpar() {
    if (confirm("Apagar base de dados?")) {
        await fetch('/config/limpar', { method: 'POST' });
        atualizar();
    }
}

async function atualizar() {
    try {
        const tempo = document.getElementById('sel_tempo').value;
        const cat = document.getElementById('sel_cat').value;
        
        const r = await fetch(`/dados?filtro=${tempo}&categoria=${cat}`);
        const d = await r.json();
        
        document.getElementById('v_total').innerText = d.total;
        document.getElementById('v_ultimo').innerText = d.lista.length > 0 ? d.lista[0].objeto : "-";
        
        const n = d.contagem;
        document.getElementById('c_person').innerText = n['Pessoa'] || 0;
        document.getElementById('c_phone').innerText = n['Telemóvel'] || 0;
        document.getElementById('c_laptop').innerText = n['Computador'] || 0;
        document.getElementById('c_bottle').innerText = (n['Garrafa'] || 0) + (n['Chávena'] || 0);
        document.getElementById('c_chair').innerText = n['Cadeira'] || 0;
        document.getElementById('c_backpack').innerText = n['Mochila'] || 0;

        if (document.getElementById('f_conf').value == 0.4 && d.ajustes) {
            document.getElementById('f_conf').value = d.ajustes.conf;
            document.getElementById('f_pac').value = d.ajustes.paciencia;
            document.getElementById('val_conf').innerText = d.ajustes.conf.toFixed(2);
            document.getElementById('val_pac').innerText = d.ajustes.paciencia;
        }

        const corpo = document.getElementById('corpo_tabela');
        corpo.innerHTML = '';
        
        d.lista.forEach(l => {
            const row = document.createElement('tr');
            row.innerHTML = `<td><strong>${l.objeto}</strong></td><td>${l.data_hora}</td>`;
            corpo.appendChild(row);
        });
    } catch (e) {
        console.error(e);
    }
}

setInterval(atualizar, 2000);
window.onload = atualizar;