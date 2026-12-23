/* ==========================================================================
   Гранит-Ростов — интерактив лендинга (vanilla JS, без зависимостей)
   ========================================================================== */
(function () {
  'use strict';

  /* ------------------------------------------------------------------------
     Настройки
     FORM_ENDPOINT: укажите URL вашего обработчика заявок (CRM, Telegram-бот,
     Formspree, Getform и т. п.). Пока значение пустое, форма работает в
     демо-режиме: показывает успех и выводит данные в консоль, ничего не отправляя.
     ------------------------------------------------------------------------ */
  var FORM_ENDPOINT = '';
  var MAX_FILES = 3;
  var MAX_FILE_SIZE = 10 * 1024 * 1024;
  var ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'];

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
  var reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------ шапка: тень при скролле */
  var header = $('.site-header');
  var onScrollHeader = function () {
    header.classList.toggle('is-scrolled', window.scrollY > 8);
  };
  onScrollHeader();
  window.addEventListener('scroll', onScrollHeader, { passive: true });

  /* ------------------------------------------------ мобильное меню */
  var navToggle = $('.nav-toggle');
  var mobileMenu = $('#mobile-menu');
  var mobileCta = $('#mobile-cta');

  function setMenu(open) {
    header.classList.toggle('is-open', open);
    navToggle.setAttribute('aria-expanded', String(open));
    navToggle.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
    mobileMenu.hidden = !open;
    document.body.classList.toggle('menu-open', open);
    updateMobileCta();
  }
  if (navToggle && mobileMenu) {
    navToggle.addEventListener('click', function () {
      setMenu(mobileMenu.hidden);
    });
    mobileMenu.addEventListener('click', function (e) {
      if (e.target.closest('a')) setMenu(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !mobileMenu.hidden) {
        setMenu(false);
        navToggle.focus();
      }
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1000 && !mobileMenu.hidden) setMenu(false);
    });
  }

  /* ------------------------------------------------ активный пункт меню */
  var navLinks = $$('.nav__link');
  var sections = ['works', 'prices', 'steps', 'contacts']
    .map(function (id) { return document.getElementById(id); })
    .filter(Boolean);
  if ('IntersectionObserver' in window && sections.length) {
    var sectionObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var id = entry.target.id;
        navLinks.forEach(function (link) {
          link.classList.toggle('is-current', link.getAttribute('href') === '#' + id);
        });
      });
    }, { rootMargin: '-45% 0px -50% 0px', threshold: 0 });
    sections.forEach(function (s) { sectionObserver.observe(s); });
  }

  /* ------------------------------------------------ появление блоков */
  var revealEls = $$('[data-reveal]');
  if (revealEls.length) {
    if ('IntersectionObserver' in window && !reducedMotion) {
      var revealObserver = new IntersectionObserver(function (entries) {
        var shown = 0;
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.style.setProperty('--reveal-delay', Math.min(shown, 5) * 70 + 'ms');
          entry.target.classList.add('is-revealed');
          revealObserver.unobserve(entry.target);
          shown += 1;
        });
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
      revealEls.forEach(function (el) { revealObserver.observe(el); });
    } else {
      revealEls.forEach(function (el) { el.classList.add('is-revealed'); });
    }
  }

  /* ------------------------------------------------ фильтр работ */
  var filterButtons = $$('.filter');
  var works = $$('.work');
  var worksGrid = $('#works-grid');

  function applyFilter(filter) {
    works.forEach(function (work) {
      var cats = (work.dataset.cats || '').split(' ');
      var show = filter === 'all' || cats.indexOf(filter) !== -1;
      var wasHidden = work.classList.contains('is-hidden');
      work.classList.toggle('is-hidden', !show);
      work.classList.remove('is-entering');
      if (show) {
        work.classList.add('is-revealed');
        if (wasHidden) {
          /* перезапуск анимации появления */
          void work.offsetWidth;
          if (!reducedMotion) work.classList.add('is-entering');
        }
      }
    });
  }
  filterButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (btn.classList.contains('is-active')) return;
      filterButtons.forEach(function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', String(active));
      });
      applyFilter(btn.dataset.filter || 'all');
    });
  });

  /* ------------------------------------------------ лайтбокс галереи */
  var lightbox = $('#lightbox');
  if (lightbox && worksGrid) {
    var lbImg = $('#lightbox-img');
    var lbTitle = $('#lightbox-title');
    var lbMeta = $('#lightbox-meta');
    var lbCount = $('#lightbox-count');
    var lbPrev = $('[data-lb-prev]', lightbox);
    var lbNext = $('[data-lb-next]', lightbox);
    var lbClose = $('[data-lb-close]', lightbox);
    var lbList = [];
    var lbIndex = 0;
    var lbTrigger = null;

    var visibleWorks = function () {
      return works.filter(function (w) { return !w.classList.contains('is-hidden'); });
    };

    var renderLightbox = function () {
      var work = lbList[lbIndex];
      if (!work) return;
      var img = $('img', work);
      var title = $('.work__title', work);
      var meta = $('.work__meta', work);
      lbImg.src = img.getAttribute('src');
      lbImg.alt = img.getAttribute('alt') || '';
      lbTitle.textContent = title ? title.textContent : '';
      lbMeta.textContent = meta ? meta.textContent : '';
      lbCount.textContent = (lbIndex + 1) + ' / ' + lbList.length;
      var multiple = lbList.length > 1;
      lbPrev.hidden = !multiple;
      lbNext.hidden = !multiple;
    };

    var stepLightbox = function (dir) {
      if (!lbList.length) return;
      lbIndex = (lbIndex + dir + lbList.length) % lbList.length;
      renderLightbox();
    };

    var openLightbox = function (work) {
      lbList = visibleWorks();
      lbIndex = Math.max(0, lbList.indexOf(work));
      lbTrigger = document.activeElement;
      renderLightbox();
      if (typeof lightbox.showModal === 'function') {
        lightbox.showModal();
      } else {
        lightbox.setAttribute('open', '');
      }
      document.body.classList.add('has-dialog');
      updateMobileCta();
    };

    var closeLightbox = function () {
      if (typeof lightbox.close === 'function') {
        lightbox.close();
      } else {
        lightbox.removeAttribute('open');
        document.body.classList.remove('has-dialog');
        updateMobileCta();
      }
    };

    worksGrid.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-lightbox]');
      if (!btn) return;
      var work = btn.closest('.work');
      if (work) openLightbox(work);
    });
    lbClose.addEventListener('click', closeLightbox);
    lbPrev.addEventListener('click', function () { stepLightbox(-1); });
    lbNext.addEventListener('click', function () { stepLightbox(1); });

    lightbox.addEventListener('click', function (e) {
      if (e.target.closest('.lightbox__figure') || e.target.closest('.lightbox__close') || e.target.closest('.lightbox__nav')) return;
      closeLightbox();
    });
    lightbox.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); stepLightbox(-1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); stepLightbox(1); }
    });
    lightbox.addEventListener('close', function () {
      document.body.classList.remove('has-dialog');
      lbImg.removeAttribute('src');
      updateMobileCta();
      if (lbTrigger && document.contains(lbTrigger)) lbTrigger.focus();
    });
  }

  /* ------------------------------------------------ выбор комплекта из прайса */
  $$('[data-package]').forEach(function (el) {
    el.addEventListener('click', function () {
      var select = $('#package');
      if (select && el.dataset.package) select.value = el.dataset.package;
      if (mobileMenu && !mobileMenu.hidden) setMenu(false);
    });
  });

  /* ------------------------------------------------ нижняя панель на мобильных */
  var formCard = $('#zayavka');
  var formInView = false;
  if (formCard && 'IntersectionObserver' in window) {
    var formObserver = new IntersectionObserver(function (entries) {
      formInView = entries[0].isIntersecting;
      updateMobileCta();
    }, { threshold: 0.12 });
    formObserver.observe(formCard);
  }
  var ctaTicking = false;
  function updateMobileCta() {
    if (!mobileCta) return;
    var isMobile = window.matchMedia('(max-width: 720px)').matches;
    var hero = $('.hero');
    var threshold = hero ? hero.offsetHeight * 0.65 : 480;
    var menuOpen = mobileMenu ? !mobileMenu.hidden : false;
    var dialogOpen = document.body.classList.contains('has-dialog');
    var show = isMobile && window.scrollY > threshold && !formInView && !menuOpen && !dialogOpen;
    mobileCta.classList.toggle('is-visible', show);
  }
  window.addEventListener('scroll', function () {
    if (ctaTicking) return;
    ctaTicking = true;
    window.requestAnimationFrame(function () {
      ctaTicking = false;
      updateMobileCta();
    });
  }, { passive: true });
  window.addEventListener('resize', updateMobileCta);
  updateMobileCta();

  /* ------------------------------------------------ форма заявки */
  var form = $('#lead-form');
  if (!form) return;

  var formHead = $('.form-head', formCard);
  var successBox = $('#form-success');
  var successText = $('#success-text');
  var resetBtn = $('#form-reset');
  var formError = $('#form-error');
  var submitBtn = $('#submit-btn');
  var nameInput = $('#name');
  var nameError = $('#name-error');
  var phoneInput = $('#phone');
  var phoneError = $('#phone-error');
  var packageSelect = $('#package');
  var commentInput = $('#comment');
  var consentInput = $('#consent');
  var consentError = $('#consent-error');
  var honeypot = $('#company');
  var fileInput = $('#files');
  var uploadZone = $('.upload', form);
  var filesList = $('#files-list');
  var filesError = $('#files-error');
  var files = [];

  /* --- ошибки полей --- */
  function showError(input, errorEl, message) {
    errorEl.textContent = message;
    errorEl.hidden = false;
    input.classList.add('is-invalid');
    input.setAttribute('aria-invalid', 'true');
  }
  function clearError(input, errorEl) {
    errorEl.textContent = '';
    errorEl.hidden = true;
    input.classList.remove('is-invalid');
    input.removeAttribute('aria-invalid');
  }
  function validateName() {
    var value = nameInput.value.trim();
    if (value.length < 2) {
      showError(nameInput, nameError, 'Пожалуйста, укажите имя — как к вам обращаться.');
      return false;
    }
    clearError(nameInput, nameError);
    return true;
  }

  /* --- телефон: маска и проверка --- */
  function phoneDigits(value) {
    var d = value.replace(/\D/g, '');
    if (!d) return '';
    if (d[0] === '8') d = '7' + d.slice(1);
    if (d[0] !== '7') d = '7' + d;
    return d.slice(0, 11);
  }
  function isValidPhone(value) {
    return /^7\d{10}$/.test(phoneDigits(value));
  }
  function formatPhone(value) {
    var d = phoneDigits(value);
    if (!d) return '';
    var out = '+7';
    if (d.length > 1) out += ' (' + d.slice(1, 4);
    if (d.length >= 4) {
      out += ')';
      if (d.length > 4) out += ' ' + d.slice(4, 7);
    }
    if (d.length >= 7) {
      out += '-' + d.slice(7, 9);
    }
    if (d.length >= 9) {
      out += '-' + d.slice(9, 11);
    }
    return out;
  }
  function validatePhone() {
    if (!isValidPhone(phoneInput.value)) {
      showError(phoneInput, phoneError, 'Укажите телефон в формате +7 (___) ___-__-__.');
      return false;
    }
    clearError(phoneInput, phoneError);
    return true;
  }
  phoneInput.addEventListener('input', function () {
    var digitsBefore = phoneInput.value.replace(/\D/g, '');
    if (digitsBefore === '8') {
      phoneInput.value = '+7';
      return;
    }
    phoneInput.value = formatPhone(phoneInput.value);
    if (phoneError && !phoneError.hidden) validatePhone();
  });
  phoneInput.addEventListener('blur', function () {
    if (phoneInput.value && !isValidPhone(phoneInput.value)) validatePhone();
  });
  phoneInput.addEventListener('focus', function () {
    if (!phoneInput.value) phoneInput.value = '+7';
  });
  phoneInput.addEventListener('keydown', function (e) {
    /* не даём стереть код страны полностью */
    if (e.key === 'Backspace' && phoneInput.value.replace(/\D/g, '').length <= 1) {
      e.preventDefault();
    }
  });

  nameInput.addEventListener('input', function () {
    if (nameError && !nameError.hidden) validateName();
  });
  nameInput.addEventListener('blur', function () {
    if (nameInput.value.trim() && !nameError.hidden) validateName();
  });

  consentInput.addEventListener('change', function () {
    if (consentInput.checked) {
      clearError(consentInput, consentError);
    }
  });

  /* --- загрузка фото --- */
  function renderFiles() {
    filesList.textContent = '';
    files.forEach(function (file, index) {
      var li = document.createElement('li');
      var name = document.createElement('span');
      name.textContent = file.name;
      var remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'upload__remove';
      remove.setAttribute('aria-label', 'Удалить файл ' + file.name);
      remove.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
      remove.addEventListener('click', function () {
        files.splice(index, 1);
        clearError(fileInput, filesError);
        renderFiles();
      });
      li.appendChild(name);
      li.appendChild(remove);
      filesList.appendChild(li);
    });
  }
  function addFiles(incoming) {
    var list = Array.prototype.slice.call(incoming || []);
    if (!list.length) return;
    var error = '';
    list.forEach(function (file) {
      var typeOk = ALLOWED_TYPES.indexOf(file.type) !== -1 || /\.(jpe?g|png|webp|heic|heif)$/i.test(file.name);
      if (!typeOk) {
        error = 'Файл «' + file.name + '» не подошёл: нужен JPG, PNG, WebP или HEIC.';
        return;
      }
      if (file.size > MAX_FILE_SIZE) {
        error = 'Файл «' + file.name + '» больше 10 МБ — пришлите его, пожалуйста, в мессенджере.';
        return;
      }
      var duplicate = files.some(function (f) {
        return f.name === file.name && f.size === file.size && f.lastModified === file.lastModified;
      });
      if (duplicate) return;
      if (files.length >= MAX_FILES) {
        error = 'Можно прикрепить не больше ' + MAX_FILES + ' файлов.';
        return;
      }
      files.push(file);
    });
    renderFiles();
    if (error) {
      showError(fileInput, filesError, error);
    } else {
      clearError(fileInput, filesError);
    }
  }
  fileInput.addEventListener('change', function () {
    addFiles(fileInput.files);
    fileInput.value = '';
  });
  if (uploadZone) {
    ['dragenter', 'dragover'].forEach(function (evt) {
      uploadZone.addEventListener(evt, function (e) {
        e.preventDefault();
        uploadZone.classList.add('is-drag');
      });
    });
    ['dragleave', 'dragend', 'drop'].forEach(function (evt) {
      uploadZone.addEventListener(evt, function (e) {
        e.preventDefault();
        uploadZone.classList.remove('is-drag');
      });
    });
    uploadZone.addEventListener('drop', function (e) {
      if (e.dataTransfer && e.dataTransfer.files) addFiles(e.dataTransfer.files);
    });
  }

  /* --- отправка --- */
  function setBusy(busy) {
    form.dataset.busy = busy ? '1' : '0';
    submitBtn.disabled = busy;
    submitBtn.classList.toggle('is-loading', busy);
    if (busy) {
      submitBtn.setAttribute('aria-busy', 'true');
    } else {
      submitBtn.removeAttribute('aria-busy');
    }
  }

  function showSuccess(name) {
    var cleanName = name ? name.charAt(0).toUpperCase() + name.slice(1) : '';
    if (successText) {
      successText.textContent = cleanName
        ? 'Спасибо, ' + cleanName + '! Перезвоним в течение 15 минут в рабочее время.'
        : 'Спасибо! Перезвоним в течение 15 минут в рабочее время.';
    }
    form.hidden = true;
    if (formHead) formHead.hidden = true;
    successBox.hidden = false;
    successBox.focus({ preventScroll: true });
    var cardTop = formCard.getBoundingClientRect().top;
    if (cardTop < 0 || cardTop > window.innerHeight * 0.6) {
      formCard.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'center' });
    }
    updateMobileCta();
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (form.dataset.busy === '1') return;
    if (formError) formError.hidden = true;

    var nameOk = validateName();
    var phoneOk = validatePhone();
    var consentOk = consentInput.checked;
    if (!consentOk) {
      showError(consentInput, consentError, 'Нужно согласие на обработку персональных данных.');
    } else {
      clearError(consentInput, consentError);
    }
    if (filesError) clearError(fileInput, filesError);

    if (!nameOk || !phoneOk || !consentOk) {
      var first = !nameOk ? nameInput : (!phoneOk ? phoneInput : consentInput);
      first.focus();
      return;
    }

    if (honeypot && honeypot.value.trim() !== '') {
      /* бот заполнил скрытое поле — молча показываем успех, ничего не отправляем */
      showSuccess('');
      return;
    }

    var formData = new FormData();
    formData.append('name', nameInput.value.trim());
    formData.append('phone', phoneInput.value.trim());
    formData.append('package', packageSelect ? packageSelect.value : '');
    formData.append('comment', commentInput ? commentInput.value.trim() : '');
    formData.append('consent', 'да');
    formData.append('page', window.location.href);
    formData.append('source', window.location.search || 'direct');
    files.forEach(function (file) { formData.append('files', file, file.name); });

    setBusy(true);

    var request;
    if (FORM_ENDPOINT) {
      request = fetch(FORM_ENDPOINT, {
        method: 'POST',
        body: formData,
        headers: { Accept: 'application/json' }
      }).then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res;
      });
    } else {
      /* Демо-режим: заявка никуда не уходит */
      request = new Promise(function (resolve) {
        window.setTimeout(resolve, 650);
      }).then(function () {
        var preview = {};
        formData.forEach(function (value, key) {
          if (key === 'files') {
            if (!preview.files) preview.files = [];
            preview.files.push(value.name + ' (' + Math.round(value.size / 1024) + ' КБ)');
          } else {
            preview[key] = value;
          }
        });
        if (window.console && console.info) {
          console.info('[Гранит-Ростов] Демо-режим: заявка не отправлена. Подключите FORM_ENDPOINT в js/main.js. Данные формы:', preview);
        }
      });
    }

    request.then(function () {
      var sentName = nameInput.value.trim();
      setBusy(false);
      showSuccess(sentName);
      form.reset();
      files = [];
      renderFiles();
      clearError(nameInput, nameError);
      clearError(phoneInput, phoneError);
      clearError(consentInput, consentError);
    }).catch(function (err) {
      setBusy(false);
      if (window.console && console.error) console.error('[Гранит-Ростов] Ошибка отправки заявки:', err);
      if (formError) {
        formError.textContent = 'Не удалось отправить заявку. Позвоните нам: +7 (863) 000-00-00 — или попробуйте ещё раз.';
        formError.hidden = false;
      }
    });
  });

  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      successBox.hidden = true;
      form.hidden = false;
      if (formHead) formHead.hidden = false;
      nameInput.focus();
    });
  }

  /* ------------------------------------------------ год в подвале */
  var yearEl = $('#year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();
