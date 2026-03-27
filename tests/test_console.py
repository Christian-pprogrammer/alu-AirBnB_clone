#!/usr/bin/python3
"""Unittests for console.HBNBCommand — all commands, hooks, and helpers."""

import os
import unittest
from io import StringIO
from unittest.mock import patch

import models
from console import HBNBCommand
from models.base_model import BaseModel
from models.engine.file_storage import FileStorage
from models.place import Place


class _ConsoleTestCase(unittest.TestCase):
    """Shared storage / file.json isolation for console tests."""

    def setUp(self):
        try:
            os.remove("file.json")
        except FileNotFoundError:
            pass
        FileStorage._FileStorage__objects = {}

    def tearDown(self):
        FileStorage._FileStorage__objects = {}
        try:
            os.remove("file.json")
        except FileNotFoundError:
            pass


class TestHBNBCommandClassAttributes(_ConsoleTestCase):
    """Class-level configuration: prompt, classes, dot_cmds, types."""

    def test_prompt_is_str(self):
        self.assertIsInstance(HBNBCommand.prompt, str)
        self.assertIn(HBNBCommand.prompt, ("(hbnb) ", ""))

    def test_classes_contains_expected_models(self):
        expected = {
            "BaseModel",
            "User",
            "Place",
            "State",
            "City",
            "Amenity",
            "Review",
        }
        self.assertEqual(set(HBNBCommand.classes.keys()), expected)
        self.assertIs(HBNBCommand.classes["BaseModel"], BaseModel)

    def test_dot_cmds(self):
        self.assertEqual(
            HBNBCommand.dot_cmds,
            ["all", "count", "show", "destroy", "update"],
        )

    def test_types_maps_numeric_place_fields(self):
        self.assertEqual(HBNBCommand.types["number_rooms"], int)
        self.assertEqual(HBNBCommand.types["latitude"], float)


class TestHBNBCommandPrecmd(_ConsoleTestCase):
    """precmd: alternate Class.command(args) syntax."""

    def test_plain_line_unchanged(self):
        cmd = HBNBCommand()
        line = "show BaseModel some-id"
        self.assertEqual(cmd.precmd(line), line)

    def test_dot_show_rewrites_to_space_form(self):
        cmd = HBNBCommand()
        out = cmd.precmd('BaseModel.show("abc-123")')
        self.assertEqual(out.strip(), "show BaseModel abc-123")

    def test_dot_all_rewrites(self):
        cmd = HBNBCommand()
        out = cmd.precmd("User.all()")
        self.assertEqual(out.strip(), "all User")

    def test_dot_count_rewrites(self):
        cmd = HBNBCommand()
        out = cmd.precmd("Place.count()")
        self.assertEqual(out.strip(), "count Place")

    def test_dot_destroy_rewrites(self):
        cmd = HBNBCommand()
        out = cmd.precmd('Review.destroy("rid-1")')
        self.assertEqual(out.strip(), "destroy Review rid-1")

    def test_dot_update_with_dict_args(self):
        cmd = HBNBCommand()
        line = 'User.update("uid", {"email": "a@b.com", "first_name": "Ann"})'
        out = cmd.precmd(line)
        self.assertIn("update User", out)
        self.assertIn("uid", out)
        self.assertIn('"email": "a@b.com"', out)

    def test_unknown_dot_command_returns_original_line(self):
        cmd = HBNBCommand()
        line = "User.not_in_dot_cmds()"
        self.assertEqual(cmd.precmd(line), line)

    def test_malformed_dot_line_returns_original(self):
        cmd = HBNBCommand()
        line = "User.show("  # invalid / incomplete
        self.assertEqual(cmd.precmd(line), line)


class TestHBNBCommandPreloopPostcmd(_ConsoleTestCase):
    """preloop and postcmd when stdin is not a TTY."""

    def test_preloop_prints_hbnb_when_not_tty(self):
        with patch("sys.__stdin__.isatty", return_value=False):
            with patch("sys.stdout", new=StringIO()) as f:
                HBNBCommand().preloop()
                self.assertEqual(f.getvalue(), "(hbnb)\n")

    def test_preloop_silent_when_tty(self):
        with patch("sys.__stdin__.isatty", return_value=True):
            with patch("sys.stdout", new=StringIO()) as f:
                HBNBCommand().preloop()
                self.assertEqual(f.getvalue(), "")

    def test_postcmd_prints_prompt_when_not_tty(self):
        with patch("sys.__stdin__.isatty", return_value=False):
            with patch("sys.stdout", new=StringIO()) as f:
                stop = HBNBCommand().postcmd(False, "help")
                self.assertFalse(stop)
                self.assertEqual(f.getvalue(), "(hbnb) ")

    def test_postcmd_silent_when_tty(self):
        with patch("sys.__stdin__.isatty", return_value=True):
            with patch("sys.stdout", new=StringIO()) as f:
                HBNBCommand().postcmd(False, "x")
                self.assertEqual(f.getvalue(), "")


class TestHBNBCommandQuitEOF(_ConsoleTestCase):
    """do_quit / do_EOF call exit; help text."""

    @patch("builtins.exit")
    def test_do_quit_calls_exit(self, mock_exit):
        HBNBCommand().onecmd("quit")
        mock_exit.assert_called_once()

    def test_help_quit(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help quit")
        self.assertIn("Exits the program", f.getvalue())

    @patch("builtins.exit")
    def test_do_EOF_prints_newline_and_exits(self, mock_exit):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("EOF")
        self.assertEqual(f.getvalue(), "\n")
        mock_exit.assert_called_once()

    def test_help_EOF(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help EOF")
        self.assertIn("Exits the program", f.getvalue())


class TestHBNBCommandEmptyline(_ConsoleTestCase):
    """emptyline override."""

    def test_emptyline_does_nothing(self):
        cmd = HBNBCommand()
        self.assertIsNone(cmd.emptyline())

    def test_onecmd_empty_string_uses_emptyline(self):
        with patch("sys.stdout", new=StringIO()) as f:
            ret = HBNBCommand().onecmd("")
        self.assertIsNone(ret)
        self.assertEqual(f.getvalue(), "")


class TestHBNBCommandCreate(_ConsoleTestCase):
    """do_create and help_create."""

    def test_create_missing_class_name(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("create")
        self.assertIn("** class name missing **", f.getvalue())

    def test_create_invalid_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("create NotAClass")
        self.assertIn("** class doesn't exist **", f.getvalue())

    def test_create_base_model_prints_id_and_persists(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("create BaseModel")
        out = f.getvalue().strip()
        self.assertTrue(out)
        self.assertIn(f"BaseModel.{out}", models.storage.all())

    def test_create_with_string_param_underscores_to_spaces(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd('create Place name="My_Lovely_Home"')
        pid = f.getvalue().strip()
        key = f"Place.{pid}"
        self.assertEqual(models.storage.all()[key].name, "My Lovely Home")

    def test_create_with_unquoted_numeric_param(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("create Place price_by_night=99")
        pid = f.getvalue().strip()
        self.assertEqual(models.storage.all()[f"Place.{pid}"].price_by_night, 99)

    def test_help_create(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help create")
        self.assertIn("Creates a class", f.getvalue())
        self.assertIn("create <className>", f.getvalue())


class TestHBNBCommandShow(_ConsoleTestCase):
    """do_show and help_show."""

    def test_show_missing_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("show")
        self.assertIn("** class name missing **", f.getvalue())

    def test_show_invalid_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("show Nope 1")
        self.assertIn("** class doesn't exist **", f.getvalue())

    def test_show_missing_id(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("show BaseModel")
        self.assertIn("** instance id missing **", f.getvalue())

    def test_show_instance_not_found(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("show BaseModel does-not-exist")
        self.assertIn("** no instance found **", f.getvalue())

    def test_show_prints_instance(self):
        with patch("sys.stdout", new=StringIO()) as f_create:
            HBNBCommand().onecmd("create BaseModel")
        oid = f_create.getvalue().strip()
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd(f"show BaseModel {oid}")
        self.assertIn(oid, f.getvalue())
        self.assertIn("BaseModel", f.getvalue())

    def test_show_ignores_trailing_args_after_id(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create User")
        uid = fc.getvalue().strip()
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd(f"show User {uid} ignored")
        self.assertIn(uid, f.getvalue())

    def test_help_show(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help show")
        self.assertIn("Shows an individual instance", f.getvalue())
        self.assertIn("show <className>", f.getvalue())


class TestHBNBCommandDestroy(_ConsoleTestCase):
    """do_destroy and help_destroy."""

    def test_destroy_missing_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("destroy")
        self.assertIn("** class name missing **", f.getvalue())

    def test_destroy_invalid_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("destroy Nope x")
        self.assertIn("** class doesn't exist **", f.getvalue())

    def test_destroy_missing_id(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("destroy BaseModel")
        self.assertIn("** instance id missing **", f.getvalue())

    def test_destroy_not_found(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("destroy BaseModel missing-id")
        self.assertIn("** no instance found **", f.getvalue())

    def test_destroy_removes_instance(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create State")
        sid = fc.getvalue().strip()
        key = f"State.{sid}"
        self.assertIn(key, models.storage.all())
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd(f"destroy State {sid}")
        self.assertNotIn(key, models.storage.all())

    def test_help_destroy(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help destroy")
        self.assertIn("Destroys an individual instance", f.getvalue())


class TestHBNBCommandAll(_ConsoleTestCase):
    """do_all and help_all."""

    def test_all_empty_storage(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("all")
        self.assertEqual(f.getvalue().strip(), "[]")

    def test_all_lists_all_instances(self):
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd("create BaseModel")
            HBNBCommand().onecmd("create User")
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("all")
        out = f.getvalue()
        self.assertIn("[", out)
        self.assertIn("BaseModel", out)
        self.assertIn("User", out)

    def test_all_invalid_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("all NotClass")
        self.assertIn("** class doesn't exist **", f.getvalue())

    def test_all_with_valid_class_currently_raises_typeerror(self):
        """FileStorage.all() accepts no args; do_all passes eval(class)."""
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd("create BaseModel")
        with self.assertRaises(TypeError):
            HBNBCommand().onecmd("all BaseModel")

    def test_help_all(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help all")
        self.assertIn("Shows all objects", f.getvalue())


class TestHBNBCommandCount(_ConsoleTestCase):
    """do_count and help_count."""

    def test_count_zero_when_empty(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("count BaseModel")
        self.assertEqual(f.getvalue().strip(), "0")

    def test_count_matches_instances(self):
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd("create City")
            HBNBCommand().onecmd("create City")
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("count City")
        self.assertEqual(f.getvalue().strip(), "2")

    def test_help_count(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help count")
        self.assertIn("count <class_name>", f.getvalue())


class TestHBNBCommandUpdate(_ConsoleTestCase):
    """do_update and help_update."""

    def test_update_missing_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("update")
        self.assertIn("** class name missing **", f.getvalue())

    def test_update_invalid_class(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("update Nope id name val")
        self.assertIn("** class doesn't exist **", f.getvalue())

    def test_update_missing_id(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("update BaseModel")
        self.assertIn("** instance id missing **", f.getvalue())

    def test_update_instance_not_found(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("update BaseModel fake-id name test")
        self.assertIn("** no instance found **", f.getvalue())

    def test_update_missing_attribute_name(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create BaseModel")
        oid = fc.getvalue().strip()
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd(f"update BaseModel {oid}  value")
        self.assertIn("** attribute name missing **", f.getvalue())

    def test_update_missing_value(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create User")
        uid = fc.getvalue().strip()
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd(f"update User {uid} first_name")
        self.assertIn("** value missing **", f.getvalue())

    def test_update_simple_attribute_quoted_value(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create User")
        uid = fc.getvalue().strip()
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd(f'update User {uid} first_name "Alice"')
        obj = models.storage.all()[f"User.{uid}"]
        self.assertEqual(obj.first_name, "Alice")

    def test_update_typed_int_field(self):
        p = Place()
        models.storage.new(p)
        pid = p.id
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd(f"update Place {pid} number_rooms 7")
        self.assertEqual(models.storage.all()[f"Place.{pid}"].number_rooms, 7)
        self.assertIsInstance(models.storage.all()[f"Place.{pid}"].number_rooms, int)

    def test_update_typed_float_field(self):
        p = Place()
        models.storage.new(p)
        pid = p.id
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd(f"update Place {pid} latitude 12.5")
        self.assertEqual(models.storage.all()[f"Place.{pid}"].latitude, 12.5)

    def test_update_with_dict_syntax(self):
        p = Place()
        models.storage.new(p)
        pid = p.id
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd(
                f'update Place {pid} {{"number_rooms": 2, "name": "X"}}'
            )
        obj = models.storage.all()[f"Place.{pid}"]
        self.assertEqual(obj.number_rooms, 2)
        self.assertEqual(obj.name, "X")


class TestHBNBCommandHelpAndMisc(_ConsoleTestCase):
    """help, unknown commands, precmd + onecmd integration."""

    def test_question_mark_alias_for_help(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("?show")
        self.assertIn("Shows an individual instance", f.getvalue())

    def test_help_lists_documented_commands(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help")
        out = f.getvalue()
        self.assertIn("Documented commands", out)
        self.assertIn("create", out)
        self.assertIn("update", out)

    def test_unknown_command_message(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("notacommand")
        self.assertIn("Unknown syntax", f.getvalue())

    def test_precmd_then_onecmd_dot_show(self):
        with patch("sys.stdout", new=StringIO()) as fc:
            HBNBCommand().onecmd("create Amenity")
        aid = fc.getvalue().strip()
        cmd = HBNBCommand()
        line = cmd.precmd(f'Amenity.show("{aid}")')
        with patch("sys.stdout", new=StringIO()) as f:
            cmd.onecmd(line)
        self.assertIn(aid, f.getvalue())

    def test_precmd_then_onecmd_dot_count(self):
        with patch("sys.stdout", new=StringIO()):
            HBNBCommand().onecmd("create Review")
        cmd = HBNBCommand()
        line = cmd.precmd("Review.count()")
        with patch("sys.stdout", new=StringIO()) as f:
            cmd.onecmd(line)
        self.assertEqual(f.getvalue().strip(), "1")

    def test_help_update(self):
        with patch("sys.stdout", new=StringIO()) as f:
            HBNBCommand().onecmd("help update")
        self.assertIn("Updates an object", f.getvalue())


if __name__ == "__main__":
    unittest.main()
