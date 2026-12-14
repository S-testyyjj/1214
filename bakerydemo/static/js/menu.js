/* 모바일 메뉴(☰)와 드롭다운 — jQuery · bootstrap.js 없이 같은 클래스(in · collapsed · open)를 토글한다 */
(function () {
    function closeDropdowns(except) {
        document.querySelectorAll('li.open').forEach(function (li) {
            if (li === except) { return; }
            li.classList.remove('open');
            var toggle = li.querySelector('[data-toggle="dropdown"]');
            if (toggle) { toggle.setAttribute('aria-expanded', 'false'); }
        });
    }

    document.addEventListener('click', function (event) {
        var toggle = event.target.closest('[data-toggle]');
        if (!toggle) {
            closeDropdowns(null);
            return;
        }
        var kind = toggle.getAttribute('data-toggle');
        if (kind === 'collapse') {
            var target = document.querySelector(toggle.getAttribute('data-target'));
            if (!target) { return; }
            event.preventDefault();
            var isOpen = target.classList.toggle('in');
            toggle.classList.toggle('collapsed', !isOpen);
            toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        } else if (kind === 'dropdown') {
            event.preventDefault();
            event.stopPropagation();
            var item = toggle.closest('li');
            closeDropdowns(item);
            var open = item.classList.toggle('open');
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        }
    });
})();
