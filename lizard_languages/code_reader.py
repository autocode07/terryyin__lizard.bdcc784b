'''
Base class for all langauge parsers
'''

import re


class CodeStateMachine(object):
    ''' the state machine '''
    # pylint: disable=R0903
    # pylint: disable=R0902
    def __init__(self, context):
        self.context = context
        self.saved_state = self._state = self._state_global
        self.last_token = None
        self.to_exit = False
        self.callback = None
        self.rut_tokens = []
        self.br_count = 0

    def next(self, state, token=None):
        self._state = state
        if token is not None:
            return self(token)

    def sm_return(self):
        self.to_exit = True

    def sub_state(self, state, callback=None, token=None):
        self.saved_state = self._state
        self.callback = callback
        self.next(state, token)

    def __call__(self, token):
        if self._state(token):
            self.next(self.saved_state)
            if self.callback:
                self.callback()
        self.last_token = token
        if self.to_exit:
            return True

    def _state_global(self, token):
        pass

    @staticmethod
    def read_inside_brackets_then(brs, end_state=None):
        def decorator(func):
            def read_inside_brackets_then_token(self, token):
                # Check if token is an opening bracket
                if token in brs:
                    self.br_count += 1
                # Check if token is a closing bracket (assume matching pairs)
                elif self.br_count > 0:
                    # Simple bracket matching - could be made more sophisticated
                    closing_brackets = {'(': ')', '[': ']', '{': '}', '<': '>'}
                    if token in closing_brackets.values():
                        self.br_count -= 1
                        if self.br_count == 0:
                            func(self, token)
                            if end_state:
                                self.next(end_state)
                            return True
                return False
            return read_inside_brackets_then_token
        return decorator

    @staticmethod
    def read_until_then(tokens):
        def decorator(func):
            def read_until_then_token(self, token):
                if token in tokens:
                    func(self, token, self.rut_tokens)
                    self.rut_tokens = []
                else:
                    self.rut_tokens.append(token)
            return read_until_then_token
        return decorator


class CodeReader(object):
    ''' CodeReaders are used to parse function structures from code of different
    language. Each language will need a subclass of CodeReader.  '''

    ext = []
    languages = None
    extra_subclasses = set()
    conditions = set(['if', 'for', 'while', '&&', '||', '?', 'catch',
                      'case'])

    def __init__(self, context):
        self.parallel_states = []
        self.context = context

    @classmethod
    def match_filename(cls, filename):
        def compile_file_extension_re(*exts):
            return re.compile(r".*\.(" + r"|".join(exts) + r")$", re.I)

        return compile_file_extension_re(*cls.ext).match(filename)

    @staticmethod
    def generate_tokens(source_code, addition=''):
        """TODO: Implement this function"""
        # Combine source code with addition
        full_code = source_code + addition
    
        # Token pattern that matches:
        # - Multi-character operators (<=, >=, ==, !=, &&, ||, ++, --, /*, */, //, etc.)
        # - String literals (single and double quoted)
        # - Numbers (integers and floats)
        # - Identifiers and keywords
        # - Single character operators and punctuation
        # - Whitespace (to be filtered out)
        token_pattern = re.compile(r'''
            <=|>=|==|!=|&&|\|\||[+]{2}|[-]{2}|[/][*]|[*][/]|[/]{2}|  # Multi-char operators
            "[^"]*"|'[^']*'|                                          # String literals
            \b\d+\.?\d*\b|                                           # Numbers
            \b[a-zA-Z_][a-zA-Z0-9_]*\b|                              # Identifiers/keywords
            [{}()\[\];,+\-*/=<>!&|?:.]|                              # Single char operators/punctuation
            \s+                                                      # Whitespace
        ''', re.VERBOSE)
    
        # Find all tokens
        tokens = token_pattern.findall(full_code)
    
        # Filter out whitespace tokens and yield the rest
        for token in tokens:
            if not token.isspace():
                yield token

    def __call__(self, tokens, reader):
        self.context = reader.context
        for token in tokens:
            for state in self.parallel_states:
                state(token)
            yield token
        self.eof()

    def eof(self):
        pass
