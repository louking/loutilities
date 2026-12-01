###########################################################################################
#       Date            Author          Reason
#       ----            ------          ------
#       12/01/26        Lou King        Create
#
#   Copyright 2026 Lou King.  All rights reserved
###########################################################################################
'''
test_userrole - tests for loutilities.user.views.userrole

Covers trimming of surrounding whitespace from the user email on the user admin
form (louking/members#758). Role, Interest, db and current_user are mocked so no
live Flask-SQLAlchemy app or flask-security session is needed.
'''
# standard
import unittest
from unittest.mock import MagicMock, patch

# pypi
from flask import Flask, g

# homegrown
from loutilities.user.views import userrole


class TestUserDbmappingEmail(unittest.TestCase):
    """user_dbmapping['email'] strips surrounding whitespace before the value is stored."""

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(userrole.user_dbmapping['email']({'email': ' a.b@example.com '}), 'a.b@example.com')

    def test_strips_trailing_tab_and_newline(self):
        self.assertEqual(userrole.user_dbmapping['email']({'email': 'a.b@example.com\t\n'}), 'a.b@example.com')

    def test_clean_value_unchanged(self):
        self.assertEqual(userrole.user_dbmapping['email']({'email': 'a.b@example.com'}), 'a.b@example.com')


class TestUserValidateEmail(unittest.TestCase):
    """
    user_validate() checks the trimmed email. The user is given one role whose
    applications include g.loutility, so the role check passes and only the email
    check can produce an error.
    """

    def setUp(self):
        self.app = Flask(__name__)
        self.loutility = MagicMock()
        self.role = MagicMock()
        self.role.applications = [self.loutility]

    def _validate(self, emailaddr):
        formdata = {'email': emailaddr, 'roles': {'id': '1'}, 'active': 'yes'}
        with self.app.app_context():
            g.loutility = self.loutility
            with patch.object(userrole, 'Role') as mock_role:
                mock_role.query.filter_by.return_value.one.return_value = self.role
                return userrole.user_validate('create', formdata)

    def test_accepts_address_with_surrounding_spaces(self):
        self.assertEqual(self._validate(' a.b@example.com '), [])

    def test_accepts_address_with_trailing_space(self):
        self.assertEqual(self._validate('a.b@example.com '), [])

    def test_rejects_invalid_address(self):
        results = self._validate('bad')
        self.assertEqual([r['name'] for r in results], ['email'])

    def test_rejects_invalid_address_with_spaces(self):
        results = self._validate(' bad ')
        self.assertEqual([r['name'] for r in results], ['email'])


class TestRolesPickerSetEmail(unittest.TestCase):
    """
    RolesPicker.set() looks up the existing user by the trimmed email, so a
    non-super-admin edit keeps the roles the editor can't see.
    """

    def test_lookup_uses_stripped_email(self):
        picker = userrole.RolesPicker.__new__(userrole.RolesPicker)
        visible = MagicMock(name='visible')
        hidden = MagicMock(name='hidden')
        existing = MagicMock()
        existing.roles = [visible, hidden]
        mock_user = MagicMock()
        mock_user.has_role.return_value = False
        mock_user.roles = [visible]

        with patch.object(userrole.DteDbRelationship, 'set', return_value=[visible]), \
             patch.object(userrole, 'current_user', mock_user), \
             patch.object(userrole, 'User') as mock_usermodel:
            mock_usermodel.query.filter_by.return_value.one_or_none.return_value = existing
            result = picker.set({'email': ' a.b@example.com '})

        mock_usermodel.query.filter_by.assert_called_once_with(email='a.b@example.com')
        self.assertEqual(result, [visible, hidden])


class TestUserCrudApiCreaterowEmail(unittest.TestCase):
    """createrow() passes the trimmed email to user_datastore.create_user()."""

    def test_create_user_gets_stripped_email(self):
        app = Flask(__name__)
        # skip the DbCrudApi __init__ chain, which needs a full Flask-SQLAlchemy setup
        api = userrole.UserCrudApi.__new__(userrole.UserCrudApi)
        api.user_datastore = MagicMock()
        api.dte = MagicMock()
        mock_user = MagicMock()
        mock_user.has_role.return_value = False

        formdata = {
            'email': ' a.b@example.com ',
            'name': 'A B',
            'given_name': 'A',
            'roles': {'id': '1'},
        }
        with app.test_request_context('/', method='POST', data={}):
            g.interest = 'myclub'
            with patch.object(userrole, 'Role'), \
                 patch.object(userrole, 'Interest'), \
                 patch.object(userrole, 'db'), \
                 patch.object(userrole, 'current_user', mock_user), \
                 patch.object(userrole, 'send_reset_password_instructions') as mock_reset:
                api.createrow(formdata)

        api.user_datastore.create_user.assert_called_once()
        self.assertEqual(api.user_datastore.create_user.call_args.kwargs['email'], 'a.b@example.com')
        mock_reset.assert_not_called()


if __name__ == '__main__':
    unittest.main()
