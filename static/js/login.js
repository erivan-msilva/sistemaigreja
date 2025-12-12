/**
 * LOGIN PAGE INTERACTIONS
 * Funcionalidades: Validação, Loading States, Password Toggle, UX Enhancements
 */

document.addEventListener('DOMContentLoaded', function() {
    // ============================================
    // INICIALIZAÇÃO
    // ============================================
    const loginForm = document.querySelector('.login-form');
    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('senha');
    const submitButton = document.querySelector('.login-submit');
    const passwordToggle = document.querySelector('.password-toggle');
    
    // ============================================
    // TOGGLE DE VISUALIZAÇÃO DE SENHA
    // ============================================
    if (passwordToggle) {
        passwordToggle.addEventListener('click', function() {
            const input = passwordInput;
            const icon = this.querySelector('i');
            
            if (input.type === 'password') {
                input.type = 'text';
                icon.classList.remove('bi-eye');
                icon.classList.add('bi-eye-slash');
                this.setAttribute('aria-label', 'Ocultar senha');
            } else {
                input.type = 'password';
                icon.classList.remove('bi-eye-slash');
                icon.classList.add('bi-eye');
                this.setAttribute('aria-label', 'Mostrar senha');
            }
        });
    }
    
    // ============================================
    // VALIDAÇÃO EM TEMPO REAL
    // ============================================
    function validateEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }
    
    function validateField(input, validationFn = null) {
        const value = input.value.trim();
        const isValid = validationFn ? validationFn(value) : value.length > 0;
        
        input.classList.remove('is-valid', 'is-invalid');
        
        if (value.length > 0) {
            if (isValid) {
                input.classList.add('is-valid');
            } else {
                input.classList.add('is-invalid');
            }
        }
        
        return isValid;
    }
    
    // Validação do email
    if (emailInput) {
        emailInput.addEventListener('blur', function() {
            validateField(this, validateEmail);
        });
        
        emailInput.addEventListener('input', function() {
            // Remove estado de erro durante a digitação
            if (this.classList.contains('is-invalid')) {
                this.classList.remove('is-invalid');
            }
        });
    }
    
    // Validação da senha
    if (passwordInput) {
        passwordInput.addEventListener('blur', function() {
            validateField(this);
        });
        
        passwordInput.addEventListener('input', function() {
            if (this.classList.contains('is-invalid')) {
                this.classList.remove('is-invalid');
            }
        });
    }
    
    // ============================================
    // LOADING STATE NO SUBMIT
    // ============================================
    if (loginForm) {
        loginForm.addEventListener('submit', function(e) {
            // Validação final
            const emailValid = validateField(emailInput, validateEmail);
            const passwordValid = validateField(passwordInput);
            
            if (!emailValid || !passwordValid) {
                e.preventDefault();
                return;
            }
            
            // Ativa loading state
            submitButton.classList.add('loading');
            submitButton.disabled = true;
            
            // Simula um delay mínimo para UX (opcional)
            setTimeout(() => {
                // O form será submetido naturalmente
                // Este timeout é apenas para mostrar o loading
            }, 300);
        });
    }
    
    // ============================================
    // ANIMAÇÕES DE FOCO APRIMORADAS
    // ============================================
    const inputs = document.querySelectorAll('.form-control-modern');
    inputs.forEach(input => {
        // Efeito de focus no label
        input.addEventListener('focus', function() {
            const container = this.closest('.form-group-modern');
            container.classList.add('focused');
        });
        
        input.addEventListener('blur', function() {
            const container = this.closest('.form-group-modern');
            container.classList.remove('focused');
        });
        
        // Efeito de preenchimento
        input.addEventListener('input', function() {
            const container = this.closest('.form-group-modern');
            if (this.value.trim().length > 0) {
                container.classList.add('filled');
            } else {
                container.classList.remove('filled');
            }
        });
        
        // Verificar se já tem valor no carregamento
        if (input.value.trim().length > 0) {
            const container = input.closest('.form-group-modern');
            container.classList.add('filled');
        }
    });
    
    // ============================================
    // KEYBOARD NAVIGATION APRIMORADA
    // ============================================
    document.addEventListener('keydown', function(e) {
        // Enter no email move para senha
        if (e.key === 'Enter' && document.activeElement === emailInput && passwordInput) {
            e.preventDefault();
            passwordInput.focus();
        }
        
        // Escape remove foco
        if (e.key === 'Escape') {
            document.activeElement.blur();
        }
    });
    
    // ============================================
    // ACESSIBILIDADE: ANÚNCIO DE ERROS
    // ============================================
    function announceError(message) {
        // Cria elemento temporário para screen readers
        const announcement = document.createElement('div');
        announcement.textContent = message;
        announcement.setAttribute('aria-live', 'polite');
        announcement.setAttribute('aria-atomic', 'true');
        announcement.style.position = 'absolute';
        announcement.style.left = '-10000px';
        announcement.style.width = '1px';
        announcement.style.height = '1px';
        announcement.style.overflow = 'hidden';
        
        document.body.appendChild(announcement);
        
        setTimeout(() => {
            document.body.removeChild(announcement);
        }, 1000);
    }
    
    // ============================================
    // TRATAMENTO DE ERROS DE SERVIDOR
    // ============================================
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('error')) {
        // Remove loading state se houver erro
        if (submitButton) {
            submitButton.classList.remove('loading');
            submitButton.disabled = false;
        }
        
        // Anuncia erro para screen readers
        announceError('Erro no login. Verifique suas credenciais.');
        
        // Foca no campo email para facilitar nova tentativa
        if (emailInput) {
            emailInput.focus();
            emailInput.select();
        }
    }
    
    // ============================================
    // DETECÇÃO DE CAPS LOCK
    // ============================================
    function detectCapsLock(e) {
        const capsLockOn = e.getModifierState && e.getModifierState('CapsLock');
        const warning = document.querySelector('.caps-lock-warning');
        
        if (capsLockOn && e.target === passwordInput) {
            if (!warning) {
                const warningEl = document.createElement('div');
                warningEl.className = 'caps-lock-warning';
                warningEl.innerHTML = '<i class="bi bi-exclamation-triangle"></i> Caps Lock está ativo';
                e.target.closest('.form-group-modern').appendChild(warningEl);
            }
        } else if (warning) {
            warning.remove();
        }
    }
    
    document.addEventListener('keydown', detectCapsLock);
    document.addEventListener('keyup', detectCapsLock);
    
    // ============================================
    // PERSISTÊNCIA DE DADOS (OPCIONAL)
    // ============================================
    const rememberCheckbox = document.getElementById('lembrar');
    
    // Carrega email salvo
    if (localStorage.getItem('rememberedEmail') && emailInput) {
        emailInput.value = localStorage.getItem('rememberedEmail');
        if (rememberCheckbox) {
            rememberCheckbox.checked = true;
        }
        // Trigger eventos para atualizar UI
        emailInput.dispatchEvent(new Event('input'));
    }
    
    // Salva email se "lembrar" estiver marcado
    if (loginForm && rememberCheckbox) {
        loginForm.addEventListener('submit', function() {
            if (rememberCheckbox.checked && emailInput.value.trim()) {
                localStorage.setItem('rememberedEmail', emailInput.value.trim());
            } else {
                localStorage.removeItem('rememberedEmail');
            }
        });
    }
    
    // ============================================
    // PERFORMANCE: PRELOAD DE RECURSOS
    // ============================================
    // Precarrega recursos que serão usados após login (opcional)
    const preloadLink = document.createElement('link');
    preloadLink.rel = 'prefetch';
    preloadLink.href = '/dashboard'; // ou primeira página após login
    document.head.appendChild(preloadLink);
    
    // ============================================
    // ANALYTICS DE UX (OPCIONAL)
    // ============================================
    function trackInteraction(action, element = null) {
        // Implementar tracking de UX se necessário
        console.log('UX Track:', action, element);
        
        // Exemplo de integração com analytics:
        // gtag('event', action, {
        //     event_category: 'login_page',
        //     event_label: element
        // });
    }
    
    // Track de eventos importantes
    if (emailInput) {
        emailInput.addEventListener('focus', () => trackInteraction('email_focus'));
    }
    
    if (passwordInput) {
        passwordInput.addEventListener('focus', () => trackInteraction('password_focus'));
    }
    
    if (submitButton) {
        submitButton.addEventListener('click', () => trackInteraction('submit_attempt'));
    }
    
    console.log('🚀 MEVAM Login System initialized');
});