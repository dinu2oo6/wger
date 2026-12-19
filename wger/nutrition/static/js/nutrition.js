/*
 This file is part of wger Workout Manager.

 wger Workout Manager is free software: you can redistribute it and/or modify
 it under the terms of the GNU Affero General Public License as published by
 the Free Software Foundation, either version 3 of the License, or
 (at your option) any later version.

 wger Workout Manager is distributed in the hope that it will be useful,
 but WITHOUT ANY WARRANTY; without even the implied warranty of
 MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 GNU General Public License for more details.

 You should have received a copy of the GNU Affero General Public License
 */

/*
 * wger Nutriton functions
 */

'use strict';

function wgerGetCsrfToken() {
  return document.querySelector('[name=csrfmiddlewaretoken]').value;
}

function updateIngredientValue(url) {
  let form = document.getElementById('nutritional-values-form');
  let params = new URLSearchParams(new FormData(form));

  fetch(url + '?' + params.toString())
    .then((response) => response.json())
    .then(function (data) {
      // Show any validation errors
      let errorContainer = document.getElementById('calculator-errors');
      errorContainer.innerHTML = '';
      if (data.errors) {
        Object.values(data.errors).forEach(function (value) {
          errorContainer.innerHTML += '<p class="ym-message">' + value + '</p>';
        });
      }

      // Replace the nutritional values. Fields without a value (e.g. sugar or
      // sodium) have no element in the page, those are simply skipped.
      let setValue = function (id, value) {
        let element = document.getElementById(id);
        if (element) {
          element.textContent = parseFloat(value).toFixed(2);
        }
      };
      setValue('value-energy', data.energy);
      setValue('value-energy-kjoule', data.energy * 4.184);
      setValue('value-protein', data.protein);
      setValue('value-carbohydrates', data.carbohydrates);
      setValue('value-carbohydrates-sugar', data.carbohydrates_sugar);
      setValue('value-fat', data.fat);
      setValue('value-fat-saturated', data.fat_saturated);
      setValue('value-fiber', data.fiber);
      setValue('value-sodium', data.sodium);
    });
}

function wgerInitIngredientDetail(url) {
  // Prevent the form from being sent
  document.getElementById('nutritional-values-form').addEventListener('submit', function (e) {
    e.preventDefault();
  });

  document.getElementById('id_amount').addEventListener('keyup', function () {
    updateIngredientValue(url);
  });

  document.getElementById('id_unit').addEventListener('change', function () {
    updateIngredientValue(url);
  });
}


/*
 * Calories calculator
 */
function wgerInitCaloriesCalculator() {
  const messages = document.getElementById('calculator-messages');
  const baseCaloriesElement = document.getElementById('id_base_calories');

  /*
   * Shows a message above the calculator. The texts are set with textContent, so
   * nothing coming from the server is interpreted as HTML
   */
  function showMessage(type, title, lines) {
    messages.replaceChildren();
    const box = document.createElement('div');
    box.className = 'alert alert-' + type;
    box.setAttribute('role', type === 'danger' ? 'alert' : 'status');

    const heading = document.createElement('div');
    heading.className = 'fw-bold';
    heading.textContent = title;
    box.appendChild(heading);

    lines.forEach(function (line) {
      const item = document.createElement('div');
      item.textContent = line;
      box.appendChild(item);
    });

    messages.appendChild(box);
    messages.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  }

  function clearMessage() {
    messages.replaceChildren();
  }

  // {"Field label": ["message", ...]} -> ["Field label: message", ...]
  function errorLines(errors) {
    return Object.entries(errors || {}).flatMap(function ([label, texts]) {
      return texts.map((text) => (label ? label + ': ' + text : text));
    });
  }

  // The base calories shown on the page, or null if they haven't been calculated
  function baseCalories() {
    const value = parseInt(baseCaloriesElement.textContent, 10);
    return Number.isFinite(value) && value > 0 ? value : null;
  }

  function postForm(form) {
    return fetch(form.getAttribute('action'), {
      method: 'POST',
      body: new URLSearchParams(new FormData(form))
    }).then((response) => response.json());
  }

  document.getElementById('form-transfer-calories').addEventListener('click', function (e) {
    e.preventDefault();
    const base = baseCalories();
    if (base === null) {
      showMessage('warning', messages.dataset.needBase, []);
      return;
    }
    clearMessage();
    document.getElementById('id_calories').value = base;
  });

  document.getElementById('add-calories-total').addEventListener('click', function (e) {
    e.preventDefault();
    const base = baseCalories();
    if (base === null) {
      showMessage('warning', messages.dataset.needBase, []);
      return;
    }
    clearMessage();
    const additionalCalories = Number(document.getElementById('id_additional_calories').value);
    document.getElementById('id_calories').value = base + additionalCalories;
  });

  document.getElementById('form-update-calories').addEventListener('click', function (e) {
    e.preventDefault();

    // The userprofile endpoint always operates on the current user's profile
    // and, like the rest of the API, only accepts JSON
    fetch('/api/v2/userprofile/', {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': wgerGetCsrfToken()
      },
      body: JSON.stringify({calories: document.getElementById('id_calories').value})
    })
      .then(function (response) {
        if (response.ok) {
          showMessage('success', messages.dataset.saved, []);
          return;
        }
        return response.json().then(function (errors) {
          const lines = errorLines({
            [messages.dataset.caloriesLabel]: [].concat(errors.calories || errors.detail || [])
          });
          showMessage('danger', messages.dataset.saveFailed, lines);
        });
      })
      .catch(() => showMessage('danger', messages.dataset.requestFailed, []));
  });

  /*
   * Calculates the BMR, the activity factor and then the base calories. This only
   * runs when a form is submitted (button or Enter key) and not on every click
   * into a field, and stops at the first form that has errors.
   */
  function calculate(e) {
    e.preventDefault();
    clearMessage();

    const bmrForm = document.getElementById('bmr-form');
    const activitiesForm = document.getElementById('activities-form');
    const resultContainers = ['bmr-result-container', 'activities-result-container'];

    function fail(title, errors) {
      resultContainers.forEach((id) => (document.getElementById(id).style.display = 'none'));
      baseCaloriesElement.textContent = '';
      showMessage('danger', title, errorLines(errors));
    }

    postForm(bmrForm)
      .then(function (data) {
        if (data.errors) {
          fail(messages.dataset.bmrFailed, data.errors);
          return;
        }

        document.getElementById('bmr-result-container').style.display = '';
        document.getElementById('bmr-result-value').textContent = data.bmr;

        return postForm(activitiesForm).then(function (activitiesData) {
          if (activitiesData.errors) {
            fail(messages.dataset.activitiesFailed, activitiesData.errors);
            return;
          }

          document.getElementById('activities-result-container').style.display = '';
          document.getElementById('activities-result-value').textContent = activitiesData.factor;
          baseCaloriesElement.textContent = activitiesData.activities;
        });
      })
      .catch(() => showMessage('danger', messages.dataset.requestFailed, []));
  }

  ['bmr-form', 'activities-form', 'base-calories-form'].forEach(function (id) {
    document.getElementById(id).addEventListener('submit', calculate);
  });
}
