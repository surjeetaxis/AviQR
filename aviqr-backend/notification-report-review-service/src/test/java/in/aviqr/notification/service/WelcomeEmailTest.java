package in.aviqr.notification.service;

import in.aviqr.notification.repository.NotificationRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class WelcomeEmailTest {
    private ElasticEmailService email;
    private Msg91Service msg91;
    private NotificationConsumer consumer;

    @BeforeEach
    void setUp() {
        email = mock(ElasticEmailService.class);
        msg91 = mock(Msg91Service.class);
        consumer = new NotificationConsumer(mock(NotificationRepository.class), mock(WaSenderWhatsAppService.class), email, msg91, mock(NightAuditPdfService.class));
    }

    @Test
    void hotelAccountsGetTheHotelWelcome() {
        when(msg91.sendWelcomeEmail(any(), any(), anyBoolean())).thenReturn(true);
        consumer.onUserRegistered(Map.of("email", "owner@stay.in", "name", "Asha", "role", "HOTEL"));
        verify(msg91).sendWelcomeEmail("owner@stay.in", "Asha", true);
        verifyNoInteractions(email);
    }

    @Test
    void restaurantOwnersGetTheRestaurantWelcome() {
        when(msg91.sendWelcomeEmail(any(), any(), anyBoolean())).thenReturn(true);
        consumer.onUserRegistered(Map.of("email", "owner@cafe.in", "name", "Ravi", "role", "OWNER"));
        verify(msg91).sendWelcomeEmail("owner@cafe.in", "Ravi", false);
        verifyNoInteractions(email);
    }

    @Test
    void customersGetNoOnboardingEmail() {
        consumer.onUserRegistered(Map.of("email", "guest@mail.in", "name", "Guest", "role", "CUSTOMER"));
        verifyNoInteractions(msg91, email);
    }

    @Test
    void fallsBackToTheOldRouteWhenMsg91FailsAndEscapesTheName() {
        when(msg91.sendWelcomeEmail(any(), any(), anyBoolean())).thenReturn(false);
        consumer.onUserRegistered(Map.of("email", "owner@cafe.in", "name", "<b>Ravi</b>", "role", "OWNER"));
        verify(email).send(eq("owner@cafe.in"), anyString(), contains("&lt;b&gt;Ravi&lt;/b&gt;"));
    }

    @Test
    void ignoresEventsWithoutAnEmail() {
        consumer.onUserRegistered(Map.of("name", "Ravi", "role", "OWNER"));
        verifyNoInteractions(msg91, email);
    }
}
