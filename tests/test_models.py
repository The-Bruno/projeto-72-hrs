import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec('pydantic'),'Pydantic ausente: validação de DTO pendente')
class ModelAcceptance(unittest.TestCase):
    def test_ca25_strict_money_and_extra_fields(self):
        from app.schemas import Simulation
        from pydantic import ValidationError
        body=dict(conta_id='ACC-02',modalidade='CREDITO_PESSOAL',valor_brl=1000,prazo_meses=12)
        self.assertEqual(Simulation(**body).valor_brl,1000)
        for value in [True,'1000',float('nan'),-1,0,1.001]:
            with self.subTest(value=value),self.assertRaises(ValidationError):Simulation(**dict(body,valor_brl=value))
        with self.assertRaises(ValidationError):Simulation(**dict(body,perfil='POUPADOR'))

    def test_ca07_ca08_ca24_explicit_confirmation(self):
        from app.schemas import Reset,PixRecipient
        from pydantic import ValidationError
        for value in [False,1,'true']:
            with self.subTest(value=value),self.assertRaises(ValidationError):Reset(confirmar=value)
        self.assertTrue(Reset(confirmar=True).confirmar)
        with self.assertRaises(ValidationError):PixRecipient(conta_id='ACC-02',consulta_id='email@example.invalid',confirmo_destinatario=True)


if __name__=='__main__':unittest.main()
