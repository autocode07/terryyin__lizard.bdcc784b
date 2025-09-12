'''
Base class for all langauge parsers
'''

import re


class CodeStateMachine(object):
    """ the state machine """

    def __init__(self, context):
        """TODO: Implement this function"""
        self.context = context
        self.state = self._state_global
        self.state_stack = []
        self.parallel_states = []

    def next(self, state, token=None):
        """TODO: Implement this function"""
        self.state = state
        if token is not None:
            return self.state(token)

    def sm_return(self):
        """TODO: Implement this function"""
        if self.state_stack:
            self.state = self.state_stack.pop()
        else:
            self.state = self._state_global

    def sub_state(self, state, callback=None, token=None):
        """TODO: Implement this function"""
        self.state_stack.append(self.state)
        self.state = state
        if callback:
            self.state_stack.append(callback)
        if token is not None:
            return self.state(token)

    def __call__(self, token):
        """TODO: Implement this function"""
        return self.state(token)

    def _state_global(self, token):
        """TODO: Implement this function"""
        # Default global state - just pass through the token
        return token

    @staticmethod
    def read_inside_brackets_then(brs, end_state=None):
        """TODO: Implement this function"""
        open_br, close_br = brs[0], brs[1]
        def _read_inside_brackets(token):
            if token == open_br:
                # Start reading inside brackets
                bracket_count = 1
                def _inside_brackets(token):
                    nonlocal bracket_count
                    if token == open_br:
                        bracket_count += 1
                    elif token == close_br:
                        bracket_count -= 1
                        if bracket_count == 0:
                            if end_state:
                                return end_state(token)
                            return token
                    return token
                return _inside_brackets
            return token
        return _read_inside_brackets

    @staticmethod
    def read_until_then(tokens):
        """TODO: Implement this function"""
        if isinstance(tokens, str):
            tokens = [tokens]
        def _read_until(token):
            if token in tokens:
                # Found target token, can transition to next state
                return token
            # Continue reading until we find the target
            return token
        return _read_until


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
