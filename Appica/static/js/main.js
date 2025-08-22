// ========== FUNCIONES GLOBALES ==========
document.addEventListener('DOMContentLoaded', function() {
    // Inicializar tooltips de Bootstrap
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Cargar notificaciones
    if (document.querySelector('#notifications-list')) {
        loadNotifications();
        setInterval(loadNotifications, 30000); // Actualizar cada 30 segundos
    }

    // Inicializar animaciones en página de login
    if (document.querySelector('.login-container')) {
        initLoginAnimation();
    }

    // Inicializar visualización 3D si existe
    if (document.querySelector('.box-3d-container')) {
        initBox3D();
    }

    // Auto-guardar formularios de procesos
    if (document.querySelector('.proceso-form')) {
        initAutoSave();
    }

    // Inicializar filtros de biblioteca
    if (document.querySelector('.filter-container')) {
        initFilters();
    }
});

// ========== NOTIFICACIONES ==========
function loadNotifications() {
    fetch('/api/notificaciones')
        .then(response => response.json())
        .then(notifications => {
            updateNotificationBadge(notifications.length);
            updateNotificationList(notifications);
        })
        .catch(error => console.error('Error cargando notificaciones:', error));
}

function updateNotificationBadge(count) {
    const badge = document.getElementById('notif-count');
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'block' : 'none';
    }
}

function updateNotificationList(notifications) {
    const list = document.getElementById('notifications-list');
    if (!list) return;

    // Limpiar lista excepto header
    const items = list.querySelectorAll('li:not(.dropdown-header):not(.dropdown-divider)');
    items.forEach(item => item.remove());

    if (notifications.length === 0) {
        list.insertAdjacentHTML('beforeend', 
            '<li><span class="dropdown-item-text text-muted">No hay notificaciones nuevas</span></li>'
        );
        return;
    }

    notifications.forEach(notif => {
        const iconClass = getNotificationIcon(notif.tipo);
        const timeAgo = getTimeAgo(notif.fecha_creacion);
        
        list.insertAdjacentHTML('beforeend', `
            <li>
                <a class="dropdown-item notification-item ${!notif.leida ? 'unread' : ''}" 
                   href="#" onclick="markAsRead(${notif.id})">
                    <div class="d-flex align-items-start">
                        <i class="${iconClass} me-2 mt-1"></i>
                        <div class="flex-grow-1">
                            <h6 class="dropdown-header mb-1">${notif.titulo}</h6>
                            <p class="mb-1 text-sm">${notif.mensaje}</p>
                            <small class="text-muted">${timeAgo}</small>
                        </div>
                    </div>
                </a>
            </li>
        `);
    });
}

function getNotificationIcon(tipo) {
    switch(tipo) {
        case 'SUCCESS': return 'fas fa-check-circle text-success';
        case 'WARNING': return 'fas fa-exclamation-triangle text-warning';
        case 'ERROR': return 'fas fa-times-circle text-danger';
        default: return 'fas fa-info-circle text-info';
    }
}

function getTimeAgo(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffInMinutes = Math.floor((now - date) / (1000 * 60));
    
    if (diffInMinutes < 1) return 'Ahora';
    if (diffInMinutes < 60) return `${diffInMinutes}m`;
    if (diffInMinutes < 1440) return `${Math.floor(diffInMinutes / 60)}h`;
    return `${Math.floor(diffInMinutes / 1440)}d`;
}

function markAsRead(notifId) {
    fetch(`/api/marcar-notificacion/${notifId}`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                loadNotifications();
            }
        });
}

// ========== ANIMACIÓN DE LOGIN ==========
function initLoginAnimation() {
    const container = document.querySelector('.leaf-animation');
    if (!container) return;

    const leaves = ['🍃', '🌿', '❄️', '🌸', '🍀', '🌱'];
    
    function createLeaf() {
        const leaf = document.createElement('div');
        leaf.className = 'leaf';
        leaf.textContent = leaves[Math.floor(Math.random() * leaves.length)];
        leaf.style.left = Math.random() * 100 + '%';
        leaf.style.animationDuration = (Math.random() * 3 + 2) + 's';
        leaf.style.opacity = Math.random() * 0.5 + 0.3;
        container.appendChild(leaf);

        // Remover hoja después de la animación
        setTimeout(() => {
            if (leaf.parentNode) {
                leaf.parentNode.removeChild(leaf);
            }
        }, 5000);
    }

    // Crear hojas periódicamente
    setInterval(createLeaf, 800);
}

// ========== VISUALIZACIÓN 3D ==========
function initBox3D() {
    const containers = document.querySelectorAll('.box-3d-container');
    
    containers.forEach(container => {
        const clienteData = JSON.parse(container.dataset.cliente || '{}');
        if (Object.keys(clienteData).length === 0) return;

        // Configuración de Three.js
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(75, container.offsetWidth / container.offsetHeight, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        
        renderer.setSize(container.offsetWidth, container.offsetHeight);
        renderer.setClearColor(0x000000, 0);
        container.appendChild(renderer.domElement);

        // Crear geometría de la caja (convertir cm a unidades 3D)
        const width = clienteData.ancho_total / 10;
        const height = clienteData.alto / 10;
        const depth = clienteData.largo / 10;
        
        const geometry = new THREE.BoxGeometry(width, height, depth);
        
        // Material con gradiente turquesa/esmeralda
        const material = new THREE.MeshPhongMaterial({
            color: 0x17a2b8,
            shininess: 100,
            transparent: true,
            opacity: 0.8
        });
        
        const box = new THREE.Mesh(geometry, material);
        scene.add(box);

        // Wireframe para mostrar bordes
        const wireframe = new THREE.WireframeGeometry(geometry);
        const line = new THREE.LineSegments(wireframe, new THREE.LineBasicMaterial({ color: 0x28a745 }));
        scene.add(line);

        // Iluminación
        const ambientLight = new THREE.AmbientLight(0x404040, 0.6);
        scene.add(ambientLight);
        
        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
        directionalLight.position.set(1, 1, 1);
        scene.add(directionalLight);

        // Posicionar cámara
        camera.position.set(width * 1.5, height * 1.5, depth * 1.5);
        camera.lookAt(0, 0, 0);

        // Animación de rotación
        function animate() {
            requestAnimationFrame(animate);
            
            box.rotation.x += 0.005;
            box.rotation.y += 0.01;
            line.rotation.x += 0.005;
            line.rotation.y += 0.01;
            
            renderer.render(scene, camera);
        }
        animate();

        // Responsivo
        window.addEventListener('resize', () => {
            if (container.offsetWidth > 0) {
                camera.aspect = container.offsetWidth / container.offsetHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(container.offsetWidth, container.offsetHeight);
            }
        });
    });
}

// ========== AUTO-GUARDADO DE PROCESOS ==========
function initAutoSave() {
    const form = document.querySelector('.proceso-form');
    if (!form) return;

    let autoSaveTimeout;
    const inputs = form.querySelectorAll('input, textarea, select');
    
    inputs.forEach(input => {
        input.addEventListener('change', () => {
            clearTimeout(autoSaveTimeout);
            autoSaveTimeout = setTimeout(autoSave, 2000);
        });
    });

    function autoSave() {
        const formData = new FormData(form);
        formData.append('accion', 'guardar');
        
        fetch(form.action, {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (response.ok) {
                showToast('Progreso guardado automáticamente', 'success');
            }
        })
        .catch(error => {
            console.error('Error en auto-guardado:', error);
        });
    }
}

// ========== FILTROS DE BIBLIOTECA ==========
function initFilters() {
    const filterForm = document.querySelector('.filter-form');
    if (!filterForm) return;

    const inputs = filterForm.querySelectorAll('input, select');
    inputs.forEach(input => {
        input.addEventListener('change', () => {
            filterForm.submit();
        });
    });
}

// ========== UTILIDADES ==========
function showToast(message, type = 'info') {
    // Crear toast dinámicamente
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    
    const toastHtml = `
        <div class="toast align-items-center text-white bg-${type} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    
    const toastElement = toastContainer.lastElementChild;
    const toast = new bootstrap.Toast(toastElement);
    toast.show();
    
    toastElement.addEventListener('hidden.bs.toast', () => {
        toastElement.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    document.body.appendChild(container);
    return container;
}

function confirmDelete(message = '¿Está seguro de que desea eliminar este elemento?') {
    return confirm(message);
}

function showLoading() {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.innerHTML = '<div class="loading-spinner"></div>';
    document.body.appendChild(overlay);
    return overlay;
}

function hideLoading(overlay) {
    if (overlay && overlay.parentNode) {
        overlay.parentNode.removeChild(overlay);
    }
}

// ========== MANEJO DE ARCHIVOS ==========
function setupFileUpload() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
        const dropArea = input.closest('.file-upload-area');
        
        if (dropArea) {
            // Drag and drop
            dropArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropArea.classList.add('dragover');
            });
            
            dropArea.addEventListener('dragleave', () => {
                dropArea.classList.remove('dragover');
            });
            
            dropArea.addEventListener('drop', (e) => {
                e.preventDefault();
                dropArea.classList.remove('dragover');
                input.files = e.dataTransfer.files;
                updateFileDisplay(input);
            });
            
            dropArea.addEventListener('click', () => {
                input.click();
            });
        }
        
        input.addEventListener('change', () => {
            updateFileDisplay(input);
        });
    });
}

function updateFileDisplay(input) {
    const file = input.files[0];
    const display = input.parentNode.querySelector('.file-display');
    
    if (display && file) {
        display.textContent = `Archivo seleccionado: ${file.name}`;
        display.style.display = 'block';
    }
}

// ========== CALCULADORAS ==========
function calculateBoxVolume(ancho, alto, largo, anchoAdicional = 0) {
    const anchoTotal = parseFloat(ancho) + parseFloat(anchoAdicional || 0);
    const volumen = (anchoTotal * parseFloat(alto) * parseFloat(largo)) / 1000000; // cm³ a m³
    const pesoVolumetrico = volumen * 167;
    
    return {
        anchoTotal: anchoTotal,
        volumen: volumen,
        pesoVolumetrico: pesoVolumetrico
    };
}

// Inicializar calculadora en tiempo real para formularios de cliente
document.addEventListener('DOMContentLoaded', function() {
    const clienteForm = document.querySelector('.cliente-form');
    if (clienteForm) {
        const inputs = clienteForm.querySelectorAll('input[type="number"]');
        inputs.forEach(input => {
            input.addEventListener('input', updateCalculations);
        });
    }
});

function updateCalculations() {
    const ancho = document.getElementById('ancho')?.value || 0;
    const alto = document.getElementById('alto')?.value || 0;
    const largo = document.getElementById('largo')?.value || 0;
    const anchoAdicional = document.getElementById('ancho_adicional')?.value || 0;
    
    if (ancho && alto && largo) {
        const calc = calculateBoxVolume(ancho, alto, largo, anchoAdicional);
        
        const anchoTotalField = document.getElementById('ancho_total');
        const volumenField = document.getElementById('volumen_display');
        const pesoVolField = document.getElementById('peso_vol_display');
        
        if (anchoTotalField) anchoTotalField.textContent = calc.anchoTotal.toFixed(2) + ' cm';
        if (volumenField) volumenField.textContent = calc.volumen.toFixed(6) + ' m³';
        if (pesoVolField) pesoVolField.textContent = calc.pesoVolumetrico.toFixed(2) + ' kg';
    }
}

// ========== GESTIÓN DE PROCESOS ==========
function addCultivo() {
    const container = document.getElementById('cultivos-container');
    const cultivoCount = container.children.length;
    
    const cultivoHtml = `
        <div class="row cultivo-item mb-2">
            <div class="col-md-4">
                <input type="text" name="cultivo_nombre_${cultivoCount}" class="form-control form-control-sm" placeholder="Nombre del cultivo">
            </div>
            <div class="col-md-3">
                <input type="number" name="cultivo_cantidad_${cultivoCount}" class="form-control form-control-sm" placeholder="Cantidad">
            </div>
            <div class="col-md-4">
                <input type="text" name="cultivo_novedad_${cultivoCount}" class="form-control form-control-sm" placeholder="Novedades">
            </div>
            <div class="col-md-1">
                <button type="button" class="btn btn-danger btn-sm" onclick="removeCultivo(this)">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', cultivoHtml);
}

function removeCultivo(button) {
    button.closest('.cultivo-item').remove();
}

function addRechazo() {
    const container = document.getElementById('rechazos-container');
    const rechazoCount = container.children.length;
    
    const rechazoHtml = `
        <div class="row rechazo-item mb-2">
            <div class="col-md-4">
                <input type="text" name="rechazo_cliente_${rechazoCount}" class="form-control form-control-sm" placeholder="Nombre del cliente">
            </div>
            <div class="col-md-4">
                <input type="text" name="rechazo_razon_${rechazoCount}" class="form-control form-control-sm" placeholder="Razón del rechazo">
            </div>
            <div class="col-md-3">
                <input type="number" name="rechazo_cantidad_${rechazoCount}" class="form-control form-control-sm" placeholder="Cantidad">
            </div>
            <div class="col-md-1">
                <button type="button" class="btn btn-danger btn-sm" onclick="removeRechazo(this)">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', rechazoHtml);
}

function removeRechazo(button) {
    button.closest('.rechazo-item').remove();
}

// ========== DOCUMENTACIÓN DINÁMICA ==========
function addClienteDocumentacion() {
    const container = document.getElementById('documentacion-container');
    const clienteCount = container.querySelectorAll('.cliente-documentacion').length;
    
    const clienteDocHtml = `
        <div class="cliente-documentacion mb-4">
            <h6 class="text-primary">Cliente ${clienteCount + 1}</h6>
            <div class="mb-2">
                <input type="text" name="cliente_nombre_${clienteCount}" class="form-control form-control-sm" placeholder="Nombre del cliente">
            </div>
            <div class="table-responsive">
                <table class="table table-sm proceso-table">
                    <thead>
                        <tr>
                            <th>Documento</th>
                            <th>Llegó</th>
                            <th>Sello</th>
                            <th>Huella</th>
                            <th>Firma</th>
                            <th>Fecha</th>
                            <th>Observaciones</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${getDocumentosGenerales(clienteCount)}
                        <tr class="table-info">
                            <td colspan="7"><strong>DOCUMENTOS ICA</strong></td>
                        </tr>
                        ${getDocumentosIca(clienteCount)}
                    </tbody>
                </table>
            </div>
            <button type="button" class="btn btn-danger btn-sm" onclick="removeClienteDocumentacion(this)">
                Eliminar Cliente
            </button>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', clienteDocHtml);
}

function getDocumentosGenerales(clienteIndex) {
    const docs = [
        'CARTA DE RESPONSABILIDAD',
        'CARTA ANTINARCOTICOS', 
        'ORDEN DE PREDESPACHO',
        'PLANILLA DE CARGUE',
        'PLANILLA DE TRASLADO DE MERCANCIA A ZONA FRANCA "MUISCA"',
        'FACTURA',
        'CEDULA DE CONDUCTOR'
    ];
    
    return docs.map((doc, index) => `
        <tr>
            <td>${doc}</td>
            <td><input type="checkbox" name="doc_${clienteIndex}_${index}_llego" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_${clienteIndex}_${index}_sello" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_${clienteIndex}_${index}_huella" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_${clienteIndex}_${index}_firma" class="form-check-input"></td>
            <td><input type="date" name="doc_${clienteIndex}_${index}_fecha" class="form-control form-control-sm"></td>
            <td><input type="text" name="doc_${clienteIndex}_${index}_observaciones" class="form-control form-control-sm"></td>
        </tr>
    `).join('');
}

function getDocumentosIca(clienteIndex) {
    const docs = [
        'SOLICITUD FITOSANITARIA',
        'FACTURA CULTIVO',
        'FACTURA ICA',
        'CARTA DESVITALIZACION',
        'CERTIFICADO FUGRAN',
        'CERTIFICADO ICA FIRMADO'
    ];
    
    return docs.map((doc, index) => `
        <tr>
            <td>${doc}</td>
            <td><input type="checkbox" name="doc_ica_${clienteIndex}_${index}_llego" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_ica_${clienteIndex}_${index}_sello" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_ica_${clienteIndex}_${index}_huella" class="form-check-input"></td>
            <td><input type="checkbox" name="doc_ica_${clienteIndex}_${index}_firma" class="form-check-input"></td>
            <td><input type="date" name="doc_ica_${clienteIndex}_${index}_fecha" class="form-control form-control-sm"></td>
            <td><input type="text" name="doc_ica_${clienteIndex}_${index}_observaciones" class="form-control form-control-sm"></td>
        </tr>
    `).join('');
}

function removeClienteDocumentacion(button) {
    button.closest('.cliente-documentacion').remove();
}
