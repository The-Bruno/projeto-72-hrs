"""Infraestrutura comum; não injeta objetos de outro domínio."""
class UseCases:
    def __init__(self, store, transport):
        self.store, self.http = store, transport
