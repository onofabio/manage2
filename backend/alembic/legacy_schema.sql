CREATE TABLE `Ateco` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `codice` varchar(50) NOT NULL,
  `descrizione` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `codice` (`codice`),
  KEY `codice_2` (`codice`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `FattureInCloud_clienti` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idLocale` int(11) NOT NULL,
  `idRemoto` int(11) NOT NULL,
  `extra` tinyint(4) DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idLocale` (`idLocale`,`idRemoto`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `FattureInCloud_cr` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `remoto` varchar(100) NOT NULL,
  `locale` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `locale` (`remoto`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `FattureInCloud_preventivi` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idLocale` int(11) NOT NULL,
  `idRemoto` int(11) NOT NULL,
  `lastUpdate` int(11) NOT NULL,
  `token` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idLocale` (`idLocale`,`idRemoto`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `FattureInCloud_preventivi_bak` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idLocale` int(11) NOT NULL,
  `idRemoto` int(11) NOT NULL,
  `lastUpdate` int(11) NOT NULL,
  `token` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idLocale` (`idLocale`,`idRemoto`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `FattureInCloud_prodotti` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idRemoto` int(11) NOT NULL,
  `codice` varchar(100) NOT NULL,
  `nome` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idRemoto` (`idRemoto`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `attachments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user` varchar(50) NOT NULL,
  `idEntity` int(11) NOT NULL,
  `entityType` varchar(10) NOT NULL,
  `fileName` varchar(100) DEFAULT NULL,
  `path` varchar(100) NOT NULL,
  `insertDateTime` datetime NOT NULL,
  `lastUpdateDateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idEntity` (`idEntity`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
CREATE TABLE `contacts` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idCustomer` int(11) DEFAULT 0,
  `keyContact` tinyint(4) DEFAULT 0,
  `title` varchar(50) DEFAULT '',
  `firstName` varchar(50) DEFAULT NULL,
  `lastName` varchar(100) DEFAULT NULL,
  `role` varchar(100) DEFAULT '',
  `email` varchar(100) DEFAULT NULL,
  `company` varchar(200) DEFAULT NULL,
  `address` varchar(200) DEFAULT NULL,
  `city` varchar(100) DEFAULT NULL,
  `zip` varchar(30) DEFAULT NULL,
  `state` varchar(50) DEFAULT NULL,
  `mobile` varchar(50) DEFAULT NULL,
  `phone` varchar(100) DEFAULT NULL,
  `firstContact` varchar(10) DEFAULT NULL,
  `officePhone` varchar(75) DEFAULT NULL,
  `officePhone2` varchar(59) DEFAULT NULL,
  `email2` varchar(100) DEFAULT NULL,
  `website` varchar(100) DEFAULT NULL,
  `note` text DEFAULT NULL,
  `vip` tinyint(4) DEFAULT 0,
  `star` tinyint(4) DEFAULT 0,
  `module_events` text DEFAULT NULL,
  `opt_out` tinyint(4) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3 COLLATE=utf8mb3_general_ci;
CREATE TABLE `customer` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `assignedUser` tinytext DEFAULT NULL,
  `insertDateTime` datetime DEFAULT NULL,
  `lastUpdateDateTime` datetime DEFAULT NULL,
  `active` tinyint(4) DEFAULT 1,
  `type` varchar(50) DEFAULT 'other',
  `status` varchar(50) DEFAULT '',
  `priority` varchar(50) DEFAULT 'Normal',
  `company` varchar(255) NOT NULL,
  `address` text DEFAULT NULL,
  `zip` varchar(5) NOT NULL,
  `city` varchar(100) NOT NULL,
  `country` varchar(50) NOT NULL,
  `state` varchar(100) NOT NULL,
  `isForeign` tinyint(4) NOT NULL DEFAULT 0,
  `telephone` varchar(20) NOT NULL,
  `fax` varchar(20) DEFAULT NULL,
  `email` varchar(255) NOT NULL,
  `pec` varchar(100) DEFAULT NULL,
  `address_operational` varchar(250) NOT NULL,
  `zip_operational` varchar(10) NOT NULL,
  `city_operational` varchar(100) NOT NULL,
  `country_operational` varchar(100) NOT NULL,
  `state_operational` varchar(100) NOT NULL,
  `telephone_operational` varchar(50) NOT NULL,
  `fax_operational` varchar(50) NOT NULL,
  `email_operational` varchar(100) NOT NULL,
  `pec_operational` varchar(100) NOT NULL,
  `vat` varchar(20) NOT NULL,
  `cf` varchar(20) NOT NULL,
  `url` varchar(255) NOT NULL,
  `contactTitle` varchar(50) DEFAULT NULL,
  `contact` varchar(255) NOT NULL,
  `contactFirstName` varchar(255) DEFAULT NULL,
  `contactRole` varchar(100) DEFAULT NULL,
  `contactEmail` varchar(255) NOT NULL,
  `contactPhone` varchar(20) DEFAULT NULL,
  `language` varchar(10) DEFAULT NULL,
  `bank` varchar(50) DEFAULT NULL,
  `bankBranch` varchar(100) DEFAULT NULL,
  `iban` varchar(50) DEFAULT NULL,
  `swift` varchar(50) DEFAULT NULL,
  `accountOwner` varchar(250) DEFAULT NULL,
  `referrer` int(11) DEFAULT NULL,
  `industries` tinytext DEFAULT NULL,
  `categories` tinytext DEFAULT NULL,
  `activities` tinytext DEFAULT NULL,
  `products` tinytext DEFAULT NULL,
  `notes` tinytext DEFAULT NULL,
  `legalStatus` varchar(30) DEFAULT '',
  `idFattureInCloud` int(11) DEFAULT NULL,
  `reliabilityColor` varchar(255) DEFAULT NULL,
  `employees` varchar(255) DEFAULT NULL,
  `revenue` varchar(255) DEFAULT NULL,
  `balanceSheet` varchar(255) DEFAULT NULL,
  `budgetUpdate` varchar(255) DEFAULT NULL,
  `autonomy` varchar(255) DEFAULT NULL,
  `ownedBy` varchar(255) DEFAULT NULL,
  `ownedIn` varchar(255) DEFAULT NULL,
  `manuallyLastUpdate` datetime DEFAULT NULL,
  `sendFaxTime` varchar(255) DEFAULT NULL,
  `reliability` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `company` (`company`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerActivities` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerCategories` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerIndustries` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerLegalStatus` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(30) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerProducts` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `customerReliability` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(50) CHARACTER SET utf8mb3 COLLATE utf8mb3_bin NOT NULL,
  `color` varchar(30) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `history` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `historyDateTime` datetime NOT NULL,
  `idEntity` int(11) NOT NULL,
  `entityType` varchar(20) NOT NULL,
  `user` varchar(50) DEFAULT 'manage',
  `message` text NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `integrations` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `enabled` tinyint(4) NOT NULL DEFAULT 1,
  `insertDateTime` datetime NOT NULL,
  `lastUpdateDateTime` datetime NOT NULL,
  `type` tinyint(4) NOT NULL,
  `name` varchar(100) NOT NULL,
  `data` text NOT NULL,
  `lastRun` varchar(50) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `type` (`type`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `integrationsTypes` (
  `id` tinyint(4) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `noteTypes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `text` varchar(50) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `notes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user` varchar(50) NOT NULL,
  `idEntity` int(11) NOT NULL,
  `entityType` varchar(10) NOT NULL,
  `text` text NOT NULL,
  `noteDateTime` datetime DEFAULT NULL,
  `insertDateTime` datetime NOT NULL,
  `lastUpdateDateTime` datetime NOT NULL,
  `noteType` tinyint(4) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idEntity` (`idEntity`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `proposal` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idCustomer` int(11) DEFAULT NULL,
  `insertDate` date DEFAULT NULL,
  `orderDate` date DEFAULT NULL,
  `invoiceDate` date DEFAULT NULL,
  `status` varchar(20) DEFAULT NULL,
  `notes` text DEFAULT NULL,
  `paymentDetails` text DEFAULT NULL,
  `description` text DEFAULT NULL,
  `invoice` varchar(10) DEFAULT NULL,
  `invoiceName` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idCustomer` (`idCustomer`),
  CONSTRAINT `proposal_ibfk_1` FOREIGN KEY (`idCustomer`) REFERENCES `customer` (`id`) ON DELETE CASCADE ON UPDATE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `proposalItems` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `idProposal` int(11) NOT NULL,
  `code` varchar(20) DEFAULT NULL,
  `description` varchar(255) NOT NULL,
  `amount` float(10,2) NOT NULL,
  `discount` float(10,2) NOT NULL DEFAULT 0.00,
  PRIMARY KEY (`id`),
  KEY `idProposal` (`idProposal`),
  CONSTRAINT `proposalItems_ibfk_1` FOREIGN KEY (`idProposal`) REFERENCES `proposal` (`id`) ON DELETE CASCADE ON UPDATE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `proposalProducts` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `code` varchar(100) NOT NULL,
  `description` varchar(250) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `referrers` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `value` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `reminderTypes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `text` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `reminders` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `creatorUser` varchar(50) DEFAULT NULL,
  `users` tinytext DEFAULT NULL,
  `idEntity` int(11) NOT NULL,
  `entityType` varchar(10) NOT NULL,
  `text` text NOT NULL,
  `dueDateTime` datetime NOT NULL,
  `alert` int(11) NOT NULL,
  `state` tinyint(4) NOT NULL DEFAULT 0,
  `email` varchar(100) DEFAULT NULL,
  `reminderType` tinyint(4) NOT NULL,
  `insertDateTime` datetime DEFAULT NULL,
  `lastUpdateDateTime` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idEntity` (`idEntity`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `schema_version` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `script` varchar(1000) NOT NULL,
  `installed_on` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `settings` (
  `name` varchar(100) NOT NULL,
  `value` text NOT NULL,
  `category` varchar(50) NOT NULL,
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
CREATE TABLE `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(100) NOT NULL,
  `password` varchar(50) NOT NULL,
  `email` varchar(150) NOT NULL,
  `administrator` tinyint(4) DEFAULT 1,
  `perms` int(11) NOT NULL DEFAULT 0,
  `superadmin` tinyint(4) DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;
