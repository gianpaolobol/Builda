# Sicurezza

Il candidato è un record di interi validati eseguito da un interprete numerico.
Il suo schema non contiene operazioni di rete, filesystem o esecuzione di codice.
La dimensione del programma, degli input, del dataset e il numero di proposte
sono limitati. Il processo Python e il database appartengono al chiamante locale.
Il servizio v1 è una facciata locale per processi fidati. Per codice nativo o
Python generato servirà un sandbox OS separato con limiti di risorse e test dedicati.

Segnalare anomalie al maintainer tramite un canale privato, con versione,
ambiente e impatto. Evitare di includere credenziali o dati personali.
