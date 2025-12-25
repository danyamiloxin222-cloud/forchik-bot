// Инициализация Telegram Web App
let tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

// Глобальные переменные
let chatId = 0;
let commands = [];
let settings = {};

// Получение данных из Telegram
try {
    const initData = tg.initDataUnsafe;
    chatId = initData?.chat?.id || 0;
    
    // Показываем информацию о чате
    if (chatId) {
        document.getElementById('chat-info').textContent = `Чат ID: ${chatId}`;
    } else {
        document.getElementById('chat-info').textContent = 'Глобальные настройки';
    }
} catch (e) {
    console.error('Error getting Telegram data:', e);
}

// Переключение табов
function switchTab(tabName) {
    // Скрываем все табы
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Убираем active у всех кнопок
    document.querySelectorAll('.tab').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Показываем выбранный таб
    document.getElementById(tabName + '-tab').classList.add('active');
    
    // Активируем кнопку
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    
    // Загружаем данные для таба
    if (tabName === 'prices') {
        loadCommands();
    } else if (tabName === 'roles') {
        loadCommandRoles();
    } else if (tabName === 'privileges') {
        loadPrivileges();
    }
}

// Показ уведомления
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type}`;
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Загрузка команд и настроек
async function loadCommands() {
    try {
        const response = await fetch(`/api/settings?chat_id=${chatId}`);
        const data = await response.json();
        
        if (data.success) {
            settings = data.settings || {};
            commands = data.commands || [];
            renderCommands(commands);
        } else {
            showToast('Ошибка загрузки данных', 'error');
        }
    } catch (e) {
        console.error('Error loading commands:', e);
        showToast('Ошибка соединения', 'error');
    }
}

// Рендеринг списка команд
function renderCommands(commandsList) {
    const container = document.getElementById('commands-list');
    container.innerHTML = '';
    
    if (commandsList.length === 0) {
        container.innerHTML = '<div class="loading">Команды не найдены</div>';
        return;
    }
    
    commandsList.forEach(cmd => {
        const card = createCommandCard(cmd);
        container.appendChild(card);
    });
}

// Создание карточки команды
function createCommandCard(cmd) {
    const card = document.createElement('div');
    card.className = 'command-card';
    card.dataset.command = cmd.name;
    card.dataset.category = cmd.category;
    
    const currentPrice = settings[cmd.name]?.price?.price || cmd.default_price || 0;
    
    card.innerHTML = `
        <div class="card-header">
            <h3>${cmd.display_name || cmd.name}</h3>
            <span class="category">${cmd.category}</span>
        </div>
        <div class="card-body">
            <p style="font-size: 12px; color: var(--tg-theme-hint-color, #999); margin-bottom: 10px;">
                ${cmd.description || ''}
            </p>
            <label>
                Цена (Слов):
                <input type="number" 
                       value="${currentPrice}" 
                       min="0"
                       data-command="${cmd.name}"
                       data-type="price"
                       onchange="updateSetting('${cmd.name}', 'price', this.value)">
            </label>
        </div>
    `;
    
    return card;
}

// Фильтрация команд
function filterCommands() {
    const searchText = document.getElementById('search').value.toLowerCase();
    const categoryFilter = document.getElementById('category-filter').value;
    
    const cards = document.querySelectorAll('.command-card');
    cards.forEach(card => {
        const commandName = card.dataset.command.toLowerCase();
        const category = card.dataset.category;
        
        const matchesSearch = commandName.includes(searchText) || 
                            card.textContent.toLowerCase().includes(searchText);
        const matchesCategory = !categoryFilter || category === categoryFilter;
        
        if (matchesSearch && matchesCategory) {
            card.classList.remove('hidden');
        } else {
            card.classList.add('hidden');
        }
    });
}

// Обновление настройки
async function updateSetting(commandName, settingType, value) {
    try {
        const response = await fetch('/api/settings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                chat_id: chatId,
                command_name: commandName,
                setting_type: settingType,
                value: settingType === 'price' ? parseInt(value) : value
            })
        });
        
        const result = await response.json();
        if (result.success) {
            showToast('Настройка сохранена!');
            // Обновляем локальные настройки
            if (!settings[commandName]) {
                settings[commandName] = {};
            }
            settings[commandName][settingType] = { [settingType === 'price' ? 'price' : settingType]: value };
        } else {
            showToast('Ошибка сохранения: ' + (result.error || 'Неизвестная ошибка'), 'error');
        }
    } catch (e) {
        console.error('Error updating setting:', e);
        showToast('Ошибка соединения', 'error');
    }
}

// Загрузка требований к ролям для команд
async function loadCommandRoles() {
    try {
        const response = await fetch(`/api/settings?chat_id=${chatId}`);
        const data = await response.json();
        
        if (data.success) {
            settings = data.settings || {};
            commands = data.commands || [];
            renderCommandRoles(commands);
        }
    } catch (e) {
        console.error('Error loading command roles:', e);
    }
}

// Рендеринг требований к ролям
function renderCommandRoles(commandsList) {
    const container = document.getElementById('command-roles-list');
    container.innerHTML = '';
    
    if (commandsList.length === 0) {
        container.innerHTML = '<div class="loading">Команды не найдены</div>';
        return;
    }
    
    const roles = ['Owner', 'Creator', 'Admin', 'Moderator', 'Helper', 'VIP', 'Veteran', 'Active', 'Member'];
    
    commandsList.forEach(cmd => {
        const item = document.createElement('div');
        item.className = 'command-role-item';
        
        const currentRole = settings[cmd.name]?.role_requirement?.role || 'Member';
        
        item.innerHTML = `
            <label>${cmd.display_name || cmd.name} (${cmd.category})</label>
            <select data-command="${cmd.name}" onchange="updateSetting('${cmd.name}', 'role_requirement', this.value)">
                ${roles.map(role => `
                    <option value="${role}" ${role === currentRole ? 'selected' : ''}>${role}</option>
                `).join('')}
            </select>
        `;
        
        container.appendChild(item);
    });
}

// Загрузка привилегий
async function loadPrivileges() {
    try {
        // Загружаем VIP настройки
        const vipResponse = await fetch(`/api/vip-benefits?chat_id=${chatId}`);
        const vipData = await vipResponse.json();
        
        if (vipData.success) {
            const benefits = vipData.benefits;
            document.getElementById('vip-earn-multiplier').value = benefits.earn_multiplier || 1.2;
            document.getElementById('vip-discount').value = benefits.discount_percent || 10;
        }
    } catch (e) {
        console.error('Error loading privileges:', e);
    }
}

// Сохранение VIP привилегий
async function saveVipBenefits() {
    try {
        const benefits = {
            earn_multiplier: parseFloat(document.getElementById('vip-earn-multiplier').value),
            discount_percent: parseInt(document.getElementById('vip-discount').value),
            free_commands: []
        };
        
        const response = await fetch('/api/vip-benefits', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                chat_id: chatId,
                benefits: benefits
            })
        });
        
        const result = await response.json();
        if (result.success) {
            showToast('VIP привилегии сохранены!');
        } else {
            showToast('Ошибка сохранения', 'error');
        }
    } catch (e) {
        console.error('Error saving VIP benefits:', e);
        showToast('Ошибка соединения', 'error');
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    loadCommands();
});


