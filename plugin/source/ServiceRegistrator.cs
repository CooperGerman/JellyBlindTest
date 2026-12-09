using JellyBlindTest.Frontend;
using JellyBlindTest.Services;
using MediaBrowser.Controller;
using MediaBrowser.Controller.Plugins;
using Microsoft.Extensions.DependencyInjection;

namespace JellyBlindTest;

public sealed class ServiceRegistrator : IPluginServiceRegistrator
{
    public void RegisterServices(IServiceCollection services, IServerApplicationHost host)
    {
        services.AddHostedService<WebClientTransformationRegistration>();
        services.AddSingleton<GameStore>();
    }
}