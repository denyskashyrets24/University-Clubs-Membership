workspace "ClubHub" "Student club memberships at a university: publish clubs, apply, decide." {

    model {
        student = person "Student" "Browses open clubs and applies for membership"
        clubPresident = person "Club President" "Publishes clubs and decides on membership requests"

        clubHub = softwareSystem "ClubHub" "Clubs, membership requests, and decisions of one university" {
            webApp = container "Web App" "Pages for students and club presidents" "HTML, JavaScript" "Browser"
            api = container "API" "Business rules and the REST API" "Python"
            database = container "Database" "Clubs, categories, membership requests, people, e-mails to send" "SQLite" "Database"
        }

        emailService = softwareSystem "E-mail Service" "Delivers e-mail notifications" "External"

        student -> webApp "Browses clubs and applies with"
        clubPresident -> webApp "Publishes clubs and decides with"
        webApp -> api "Calls" "JSON/HTTP"
        api -> database "Reads and writes" "SQL"
        api -> emailService "Sends notifications through" "SMTP"
    }

    views {
        systemContext clubHub "context" {
            include *
            autolayout tb
        }

        container clubHub "containers" {
            include *
            autolayout tb
        }

        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #1168bd
                color #ffffff
            }
            element "External" {
                background #999999
                color #ffffff
            }
            element "Container" {
                background #438dd5
                color #ffffff
            }
            element "Browser" {
                shape WebBrowser
            }
            element "Database" {
                shape Cylinder
            }
        }
    }
}
