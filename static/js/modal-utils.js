/**
 * Utilitários para Modais SaaS Profissionais
 */

class ModalUtils {
    /**
     * Exibe um modal de confirmação estilizado
     * @param {Object} options - Opções do modal
     * @returns {Promise<boolean>} - True se confirmado, False se cancelado
     */
    static confirm(options = {}) {
        return new Promise((resolve) => {
            const defaults = {
                title: 'Confirmar Ação',
                message: 'Deseja realmente continuar?',
                type: 'warning', // success, danger, warning, info
                icon: 'bi-question-circle-fill',
                confirmText: 'Confirmar',
                cancelText: 'Cancelar',
                confirmClass: 'btn-primary',
                danger: false
            };

            const config = { ...defaults, ...options };

            // Ajustar para ação perigosa
            if (config.danger) {
                config.type = 'danger';
                config.icon = 'bi-exclamation-triangle-fill';
                config.confirmClass = 'btn-danger';
            }

            // Ícones por tipo
            const typeIcons = {
                success: 'bi-check-circle-fill',
                danger: 'bi-exclamation-triangle-fill',
                warning: 'bi-exclamation-circle-fill',
                info: 'bi-info-circle-fill'
            };

            const iconClass = config.icon || typeIcons[config.type];

            // Remover modal anterior se existir
            const existingModal = document.getElementById('dynamicConfirmModal');
            if (existingModal) {
                existingModal.remove();
            }

            // HTML do modal
            const modalHTML = `
                <div class="modal fade" id="dynamicConfirmModal" tabindex="-1" data-bs-backdrop="static">
                    <div class="modal-dialog modal-dialog-centered">
                        <div class="modal-content modal-${config.type}">
                            <div class="modal-header">
                                <h5 class="modal-title">
                                    <i class="bi ${iconClass}"></i>
                                    ${config.title}
                                </h5>
                                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                            </div>
                            <div class="modal-body text-center py-4">
                                <div class="modal-confirm-icon ${config.type}">
                                    <i class="bi ${iconClass}"></i>
                                </div>
                                <p class="modal-confirm-message">${config.message}</p>
                                ${config.details ? `<p class="modal-confirm-details">${config.details}</p>` : ''}
                            </div>
                            <div class="modal-footer justify-content-center">
                                <button type="button" class="btn btn-secondary px-4" data-bs-dismiss="modal">
                                    <i class="bi bi-x-lg me-2"></i>${config.cancelText}
                                </button>
                                <button type="button" class="btn ${config.confirmClass} px-4" id="dynamicConfirmBtn">
                                    <i class="bi bi-check-lg me-2"></i>${config.confirmText}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // Adicionar ao DOM
            document.body.insertAdjacentHTML('beforeend', modalHTML);

            const modalElement = document.getElementById('dynamicConfirmModal');
            const modal = new bootstrap.Modal(modalElement);

            // Event listeners
            document.getElementById('dynamicConfirmBtn').addEventListener('click', () => {
                modal.hide();
                resolve(true);
            });

            modalElement.addEventListener('hidden.bs.modal', () => {
                modalElement.remove();
                resolve(false);
            });

            modal.show();
        });
    }

    /**
     * Modal de sucesso
     */
    static success(message, title = 'Sucesso!') {
        return this.confirm({
            title: title,
            message: message,
            type: 'success',
            confirmText: 'OK',
            confirmClass: 'btn-success'
        });
    }

    /**
     * Modal de erro
     */
    static error(message, title = 'Erro') {
        return this.confirm({
            title: title,
            message: message,
            type: 'danger',
            confirmText: 'Entendi',
            confirmClass: 'btn-danger'
        });
    }

    /**
     * Modal de aviso
     */
    static warning(message, title = 'Atenção') {
        return this.confirm({
            title: title,
            message: message,
            type: 'warning',
            confirmText: 'OK',
            confirmClass: 'btn-warning'
        });
    }

    /**
     * Modal de deletar
     */
    static async deleteConfirm(itemName) {
        return await this.confirm({
            title: 'Excluir Item',
            message: `Tem certeza que deseja excluir <strong>${itemName}</strong>?`,
            details: 'Esta ação não pode ser desfeita.',
            danger: true,
            confirmText: 'Excluir'
        });
    }
}

// Exportar globalmente
window.ModalUtils = ModalUtils;
