# -*- coding: utf-8 -*-

# This file is part of wger Workout Manager.
#
# wger Workout Manager is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# wger Workout Manager is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with Workout Manager.  If not, see <http://www.gnu.org/licenses/>.

# Standard Library
import json
import logging

# Django
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render

# wger
from wger.nutrition.forms import (
    BmrForm,
    DailyCaloriesForm,
    PhysicalActivitiesForm,
)


logger = logging.getLogger(__name__)
"""
Protein calculator views
"""


@login_required
def view(request):
    """
    The basal metabolic rate detail page
    """

    form_data = {
        'age': request.user.userprofile.age,
        'height': request.user.userprofile.height,
        'gender': request.user.userprofile.gender,
        # No weight entry yet: leave the field empty instead of prefilling a 0
        'weight': request.user.userprofile.weight or None,
    }

    context = {
        'form': BmrForm(initial=form_data),
        'form_activities': PhysicalActivitiesForm(instance=request.user.userprofile),
        'form_calories': DailyCaloriesForm(instance=request.user.userprofile),
    }

    return render(request, 'rate/form.html', context)


def _form_errors(form) -> dict[str, list[str]]:
    """
    The errors of a form as {field label: [messages]}, for display in the page

    Errors that don't belong to a field are listed under an empty label
    """
    errors = {}
    for field, messages in form.errors.items():
        label = '' if field == '__all__' else str(form.fields[field].label or field)
        errors[label] = [str(message) for message in messages]
    return errors


@login_required
def calculate_bmr(request):
    """
    Calculates the basal metabolic rate.

    Currently only the Mifflin-St.Jeor-Formel is supported
    """

    data = {}

    form = BmrForm(data=request.POST, instance=request.user.userprofile)
    if form.is_valid():
        form.save()

        # Create a new weight entry only if the weight changed, otherwise every
        # calculation would add a duplicate entry to the weight history
        profile = request.user.userprofile
        if form.cleaned_data['weight'] != profile.weight:
            profile.user_bodyweight(form.cleaned_data['weight'])

        bmr = request.user.userprofile.calculate_basal_metabolic_rate()
        result = {'bmr': '{0:.0f}'.format(bmr)}
        data = json.dumps(result)
    else:
        logger.debug(form.errors)
        data['bmr'] = str(form.errors)
        data['errors'] = _form_errors(form)
        data = json.dumps(data)

    # Return the results to the client
    return HttpResponse(data, 'application/json')


@login_required
def calculate_activities(request):
    """
    Calculates the calories needed by additional physical activities
    """

    data = {}

    form = PhysicalActivitiesForm(data=request.POST, instance=request.user.userprofile)
    if form.is_valid():
        form.save()

        # Calculate the activities factor and the total calories
        factor = request.user.userprofile.calculate_activities()
        total = request.user.userprofile.calculate_basal_metabolic_rate() * factor
        result = {'activities': '{0:.0f}'.format(total), 'factor': '{0:.2f}'.format(factor)}
        data = json.dumps(result)

    else:
        logger.debug(form.errors)
        data['activities'] = str(form.errors)
        data['errors'] = _form_errors(form)
        data = json.dumps(data)

    # Return the results to the client
    return HttpResponse(data, 'application/json')
