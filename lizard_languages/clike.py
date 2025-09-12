'''
Language parser for C, C++ -like languages.
'''

import re
import itertools
from .code_reader import CodeStateMachine, CodeReader


class CCppCommentsMixin(object):  # pylint: disable=R0903

    @staticmethod
    def get_comment_from_token(token):
        if token.startswith("/*") or token.startswith("//"):
            return token[2:]


# pylint: disable=R0903
class CLikeReader(CodeReader, CCppCommentsMixin):
    ''' This is the reader for C, C++ and Java. '''

    ext = ["c", "cpp", "cc", "mm", "cxx", "h", "hpp"]
    language_names = ['cpp', 'c']
    macro_pattern = re.compile(r"#\s*(\w+)\s*(.*)", re.M | re.S)

    def __init__(self, context):
        super(CLikeReader, self).__init__(context)
        self.parallel_states = (
                CLikeNestingStackStates(context),
                CLikeStates(context),
                CppRValueRefStates(context))

    def preprocess(self, tokens):
        tilde = False
        for token in tokens:
            if token == '~':
                tilde = True
            elif tilde:
                tilde = False
                yield "~" + token
            elif not token.isspace() or token == '\n':
                macro = self.macro_pattern.match(token)
                if macro:
                    if macro.group(1) in ('if', 'ifdef', 'elif'):
                        self.context.add_condition()
                    elif macro.group(1) == 'include':
                        yield "#include"
                        yield macro.group(2) or "\"\""
                    for _ in macro.group(2).splitlines()[1:]:
                        yield '\n'
                else:
                    yield token


class CppRValueRefStates(CodeStateMachine):
    # pylint: disable=R0903

    def _state_global(self, token):
        if token == "&&":
            self.next(self._r_value_ref)
        elif token == "typedef":
            self.next(self._typedef)

    @CodeStateMachine.read_until_then('=;{})')
    def _r_value_ref(self, token, _):
        if token == "=":
            self.context.add_condition(-1)
        self.next(self._state_global)

    @CodeStateMachine.read_until_then(';')
    def _typedef(self, _, tokens):
        self.context.add_condition(-tokens.count("&&"))


class CLikeNestingStackStates(CodeStateMachine):

    def _state_global(self, token):
        """TODO: Implement this function"""
        if token in ('namespace', 'class', 'struct', 'union'):
            self.next(self._read_namespace)

    @CodeStateMachine.read_until_then('({;')
    def _read_namespace(self, token, saved):
        """TODO: Implement this function"""
        if token == '(':
            self.next(self._state_global)
        elif token == ';':
            self.next(self._state_global)
        elif token == '{':
            self.context.start_new_namespace(' '.join(saved))
            self.next(self._state_global)


# pylint: disable=R0903
class CLikeStates(CodeStateMachine):
    """ This is the reader for C, C++ and Java. """
    parameter_bracket_open = '(<'
    parameter_bracket_close = ')>'

    def __init__(self, context):
        super(CLikeStates, self).__init__(context)
        self._state = self._state_global

    def start_new_function(self, name):
        self.context.start_new_function(name)

    def _state_global(self, token):
        if token in ('~', 'operator'):
            self._state = self._state_operator
        elif not token[0].isdigit() and token not in ('*', '&', '{', '}', ';', '='):
            self._state = self._state_function
            self._state(token)

    def _state_function(self, token):
        if token == '<':
            self._state = self._state_template_in_name
        elif token == '(':
            self.start_new_function(self.context.current_function)
            self._state = self._state_dec
        elif token.isspace():
            self._state = self._state_name_with_space
        elif token in (';', '=', '{', '}'):
            self._state = self._state_global
        else:
            self.context.current_function = token

    @CodeStateMachine.read_inside_brackets_then('<>', '_state_function')
    def _state_template_in_name(self, token):
        pass

    def _state_operator(self, token):
        if token == 'operator':
            self._state = self._state_operator_next
        else:
            self.context.current_function = '~' + token
            self._state = self._state_function

    def _state_operator_next(self, token):
        self.context.current_function = 'operator' + token
        self._state = self._state_function

    def _state_name_with_space(self, token):
        if token == '(':
            self.start_new_function(self.context.current_function)
            self._state = self._state_dec
        elif not token.isspace():
            self._state = self._state_global

    @CodeStateMachine.read_inside_brackets_then('()', '_state_dec_to_imp')
    def _state_dec(self, token):
        self.context.add_to_function_name(" " + token)
        self.context.parameter_count += token.count(',') + (1 if token.strip() else 0)

    def _state_dec_to_imp(self, token):
        if token == 'throw':
            self._state = self._state_throw
        elif token == ':':
            self._state = self._state_initialization_list
        elif token == '{':
            self._state = self._state_entering_imp
        elif token == ';':
            self.context.end_of_function()
            self._state = self._state_global
        elif token.isalnum():
            self._state = self._state_old_c_params

    def _state_throw(self, token):
        if token == ':':
            self._state = self._state_initialization_list
        elif token == '{':
            self._state = self._state_entering_imp
        elif token == ';':
            self.context.end_of_function()
            self._state = self._state_global

    def _state_old_c_params(self, token):
        if token == '{':
            self._state = self._state_entering_imp
        elif token == ';':
            self.context.end_of_function()
            self._state = self._state_global

    def _state_initialization_list(self, token):
        if token == '{':
            self._state = self._state_entering_imp
        elif not token.isspace() and token != ',':
            self._state = self._state_one_initialization
            self._state(token)

    @CodeStateMachine.read_until_then('({')
    def _state_one_initialization(self, token, _):
        if token == '(':
            self._state = self._state_initialization_value1
        elif token == '{':
            self._state = self._state_entering_imp

    @CodeStateMachine.read_inside_brackets_then('()')
    def _state_initialization_value1(self, _):
        self._state = self._state_initialization_list

    @CodeStateMachine.read_inside_brackets_then('{}')
    def _state_initialization_value2(self, _):
        self._state = self._state_initialization_list

    def _state_entering_imp(self, token):
        self._state = self._state_imp

    @CodeStateMachine.read_inside_brackets_then('{}')
    def _state_imp(self, _):
        self.context.end_of_function()
        self._state = self._state_global
