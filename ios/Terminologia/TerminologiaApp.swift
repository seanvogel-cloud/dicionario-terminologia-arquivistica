import SwiftUI

/// App do iPhone. Tem uma tela só, que mostra o dicionário guardado dentro do próprio app.
@main
struct TerminologiaApp: App {
    var body: some Scene {
        WindowGroup {
            TelaWeb()
                .background(Color("Marca"))
                .ignoresSafeArea()
        }
    }
}
