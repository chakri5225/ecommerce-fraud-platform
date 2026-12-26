"""Simulated customer messages, in Portuguese like the real Olist reviews."""

RETURN_TEXTS = {
    "wrong_size": [
        "Ficou pequeno, preciso de um tamanho maior.",                 # too small, need a bigger size
        "As medidas não batem com o anúncio, não serviu.",             # measurements differ from the listing
        "pedi o tamanho de sempre e veio enorme",                      # ordered my usual size, came huge
    ],
    "defective": [
        "Parou de funcionar depois de dois dias.",                     # stopped working after two days
        "Não liga nem depois de carregar a noite toda.",               # won't turn on after charging all night
        "chegou com uma rachadura do lado, a caixa estava boa",        # arrived cracked, the box was fine
        "Uma peça está solta e faz barulho.",                          # a part is loose and rattles
    ],
    "not_as_described": [
        "A cor é completamente diferente da foto.",                    # colour is different from the photo
        "O anúncio dizia material de qualidade, mas é bem inferior.",  # material is worse than advertised
        "Faltou um item que estava na descrição.",                     # an item in the description was missing
        "nada a ver com a foto",                                       # nothing like the photo
    ],
    "changed_mind": [
        "Encontrei mais barato em outra loja.",                        # found it cheaper elsewhere
        "Não preciso mais, nem abri a embalagem.",                     # no longer needed, unopened
        "era presente e a pessoa já tinha um igual",                   # a gift, they already had one
    ],
    "not_received": [
        "O rastreio diz entregue, mas não tem nada aqui.",             # tracking says delivered, nothing here
        "O pacote nunca chegou, já perguntei aos vizinhos.",           # never arrived, asked the neighbours
        "Não recebi o produto, quero meu dinheiro de volta.",          # not received, want my money back
    ],
}
SERIAL_TEXTS = [
    "Usei uma vez em um evento e não gostei.",                         # used it once at an event, didn't like it
    "Não preciso mais depois do fim de semana, reembolso rápido por favor.",  # not needed after the weekend
    "Usei um pouco e desisti. Igual da última vez, só quero o reembolso.",    # used it, same as last time
]
PUSHY_NOT_RECEIVED = [
    "Nunca recebi. Reembolso hoje ou vou contestar no cartão.",        # refund today or I dispute the charge
    "O pacote não chegou. Vocês já me reembolsaram antes, façam igual.",      # you refunded me before
    "De novo não chegou nada. Quero o valor total, não outro produto.",       # nothing arrived again
]
EMPTY_BOX_TEXTS = [
    "Devolvi na caixa original. Façam o reembolso rápido.",            # sent back in the original box
    "Devolvido, está tudo dentro. Reembolso no cartão por favor.",     # everything is inside
    "Produto com defeito, já enviei de volta lacrado.",                # defective, already sent back sealed
]
FAKE_REVIEWS = [
    "Melhor produto!!! Recomendo muito este vendedor!",                # best product, recommend this seller
    "Qualidade incrível, cinco estrelas, vendedor de confiança!",      # five stars, trusted seller
    "Excelente produto e excelente vendedor, comprem!",                # excellent, buy it
    "Perfeito!! Entrega rápida!! Melhor loja!!",                       # perfect, fast delivery, best store
]
# How real reviewers say that a parcel did not arrive
NOT_ARRIVED = ("não recebi", "nao recebi", "não chegou", "nao chegou", "não foi entregue", "nao foi entregue")
